"""devkit adopt：非破坏式接入已有项目（ADR 0017）。

只创建不存在的文件；已有且不同的文件绝不修改，期望版本写到 .devkit/proposed/ 待用户合并。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from devkit import __version__
from devkit.core import manifest, vendor
from devkit.core.templates import materialize
from devkit.runtime import gen_adapters, upstream_skills

PROPOSED_DIR = ".devkit/proposed"
HOOKS_MANUAL = "手动设置：git config core.hooksPath githooks（或把 githooks/pre-commit 合并进现有钩子）"


class AdoptError(Exception):
    """adopt 的前置条件不满足。"""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _expected_tree(dest: Path, name: str) -> None:
    """在 dest 里按 init 的方式生成期望树。"""
    materialize(dest, name, date.today().isoformat())
    vendor.vendor(dest)
    if gen_adapters.main(["--root", str(dest)]) != 0:
        raise AdoptError("生成适配文件失败")


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def _setup_hooks(root: Path) -> str:
    """按条件设置 core.hooksPath，返回报告行。"""
    inside = _git(root, "rev-parse", "--is-inside-work-tree")
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return "目标不是 git 仓库，未执行 git init；需要时自行 git init 后设置 core.hooksPath githooks"
    current = _git(root, "config", "--get", "core.hooksPath").stdout.strip()
    if current:
        return f"core.hooksPath 已设为 {current}，未改动。{HOOKS_MANUAL}"
    hooks = Path(_git(root, "rev-parse", "--git-path", "hooks").stdout.strip())
    hooks = hooks if hooks.is_absolute() else root / hooks
    if hooks.is_dir() and any(f.is_file() and not f.name.endswith(".sample") for f in hooks.iterdir()):
        return f"{hooks} 里已有钩子（可能是 husky 等），未设置 core.hooksPath，避免让原钩子失效。{HOOKS_MANUAL}"
    _git(root, "config", "core.hooksPath", "githooks")
    return "已设置 core.hooksPath=githooks"


def _safe_target(root: Path, rel: str) -> Path:
    try:
        return manifest.project_path(root, rel)
    except manifest.UnsafeProjectPath as exc:
        raise AdoptError(str(exc)) from exc


def _load(root: Path) -> dict | None:
    path = _safe_target(root, manifest.MANIFEST)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        if path.is_symlink():
            raise AdoptError(f"{path} 指向不存在的清单，请先恢复清单") from None
        return None
    except (OSError, ValueError) as e:
        raise AdoptError(f"{path} 无法读取，请先恢复清单：{e}") from e
    if not (
        isinstance(data, dict)
        and data.get("created")
        and isinstance(data.get("files"), dict)
        and isinstance(data.get("options", {}), dict)
        and isinstance(data.get("pending", []), list)
        and all(isinstance(rel, str) for rel in data.get("pending", []))
    ):
        raise AdoptError(f"{path} 内容不完整，请先恢复清单")
    return data


def _save(root: Path, data: dict) -> None:
    path = _safe_target(root, manifest.MANIFEST)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def adopt_project(target: Path, name: str) -> list[str]:
    """接入已有项目，返回要打印的信息行。"""
    if not target.is_dir():
        raise AdoptError(f"{target} 不存在或不是目录")
    root = target.resolve()
    data = _load(root)
    if data is not None:
        pending = data.get("pending", [])
        lines = [f"{root} 已接入。升级前可运行 devkit upgrade --dry-run。"]
        if pending:
            lines.append("待合并文件（合并后运行 devkit adopt --done <路径>）：")
            lines.extend(f"  {rel}" for rel in pending)
        return lines
    files = {}
    data = {}
    created: list[str] = []
    skipped = 0
    conflicts: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        exp = Path(td) / "exp"
        _expected_tree(exp, name)
        expected = manifest.list_files(exp)
        try:
            manifest.validate_inbox_scaffold(root, expected)
        except manifest.UnsafeProjectPath as exc:
            raise AdoptError(str(exc)) from exc
        native = upstream_skills.expected_dirs(map(Path, expected))
        problems = upstream_skills.conflicts(root, native)
        project_sources = {Path("toolkit/skills") / d.name for d in native}
        problems.extend(
            upstream_skills.collision(p)
            for p in sorted(project_sources)
            if (root / p).exists() or (root / p).is_symlink()
        )
        if problems:
            raise AdoptError("；".join(problems))
        for rel in expected:
            _safe_target(root, rel)
            _safe_target(root, f"{manifest.BASE_DIR}/{rel}")
            prop = _safe_target(root, f"{PROPOSED_DIR}/{rel}")
            if prop.exists() and (not prop.is_file() or prop.read_bytes() != (exp / rel).read_bytes()):
                raise AdoptError(f"已有其他待合并文件，请先核对：{prop.relative_to(root)}")
        for rel in expected:
            want = (exp / rel).read_bytes()
            dest = root / rel
            if not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(want)
                dest.chmod((exp / rel).stat().st_mode & 0o777)
                created.append(rel)
                files[rel] = {"class": manifest.classify(rel), "sha256": _sha(want)}
                if manifest.classify(rel) == "merge":
                    manifest.save_base(root, rel)
            elif dest.is_file() and dest.read_bytes() == want:
                skipped += 1
                (root / PROPOSED_DIR / rel).unlink(missing_ok=True)
            else:
                prop = root / PROPOSED_DIR / rel
                prop.parent.mkdir(parents=True, exist_ok=True)
                prop.write_bytes(want)
                conflicts.append(rel)
    hook_line = _setup_hooks(root)
    data.update(devkit_version=__version__, template_version=__version__, options={"name": name})
    data.setdefault("created", date.today().isoformat())
    data.update(files=files, pending=sorted(conflicts))
    _save(root, data)
    lines = [
        f"已接入 {name}：{root}",
        f"创建 {len(created)} 个，跳过 {skipped} 个（内容相同），待合并 {len(conflicts)} 个",
    ]
    lines.append(f"git：{hook_line}")
    if conflicts:
        lines.append("待合并（已有文件未修改，建议版本在 proposed）：")
        lines += [f"  {rel}  <-  {PROPOSED_DIR}/{rel}" for rel in conflicts]
        lines.append("下一步：逐个合并后运行 devkit adopt --done <路径>（待合并期间 C001、S001 只给警告）")
    return lines


def mark_done(root: Path, rel: str) -> list[str]:
    """确认 rel 已合并：移出 pending、删除 proposed、登记模板基线。"""
    root = root.resolve()
    rel = Path(rel).as_posix().removeprefix("./")
    f = _safe_target(root, rel)
    _safe_target(root, f"{manifest.BASE_DIR}/{rel}")
    _safe_target(root, f"{PROPOSED_DIR}/{rel}")
    if not f.is_file():
        raise AdoptError(f"{rel} 不存在，无法确认合并")
    data = _load(root)
    if data is None:
        raise AdoptError(f"{root} 没有 {manifest.MANIFEST}，请先接入项目")
    pending = list(data.get("pending", []))
    if rel not in pending:
        raise AdoptError(f"{rel} 不在待合并清单里")
    pending.remove(rel)
    cls = manifest.classify(rel)
    prop = root / PROPOSED_DIR / rel
    upstream = prop.read_bytes() if prop.is_file() else None
    if cls == "merge" and upstream is not None:
        base = root / manifest.BASE_DIR / rel
        base.parent.mkdir(parents=True, exist_ok=True)
        base.write_bytes(upstream)
    if prop.is_file():
        prop.unlink()
    recorded = upstream if upstream is not None and cls in ("managed", "merge") else f.read_bytes()
    data.setdefault("files", {})[rel] = {"class": cls, "sha256": _sha(recorded)}
    data["pending"] = sorted(pending)
    _save(root, data)
    return [f"已确认 {rel}，剩余待合并 {len(pending)} 个"]
