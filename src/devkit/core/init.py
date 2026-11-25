"""devkit init：从包内模板创建新项目。"""

from __future__ import annotations

import subprocess
from datetime import date
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path

from devkit import __version__
from devkit.core import manifest, vendor
from devkit.runtime import gen_adapters

NEXT_STEPS = (
    "接下来四步：",
    "  1. 先和 Agent 讨论这个项目",
    "  2. 写 docs/architecture/00-overview.md",
    "  3. 需要时再运行 Agent 自带的初始化，把结论写进 AGENTS.md（CLAUDE.md 只保留 @AGENTS.md 一行，检查会拦截）",
    "  4. 最后用 devkit-split 拆分模块",
)


class InitError(Exception):
    """init 的前置条件不满足。"""


def render(text: str, name: str, today: str) -> str:
    """替换项目名与日期占位符，其余占位符原样保留。"""
    return text.replace("{{项目名}}", name).replace("{{日期}}", today).replace("{{YYYY-MM-DD}}", today)


def _copy_tree(src: Traversable, dest: Path, name: str, today: str, verbatim: bool = False) -> int:
    """递归复制模板。下划线开头的路径（如 modules/_node-template）本身是模板，原样复制，不替换占位符。"""
    count = 0
    dest.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.name == "__pycache__":
            continue
        keep = verbatim or item.name.startswith("_")
        if item.is_dir():
            count += _copy_tree(item, dest / item.name, name, today, keep)
            continue
        data = item.read_bytes()
        if not keep:
            try:
                data = render(data.decode("utf-8"), name, today).encode("utf-8")
            except UnicodeDecodeError:
                pass
        (dest / item.name).write_bytes(data)
        count += 1
    return count


def _in_git_repo(path: Path) -> bool:
    r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=path, capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "true"


def _git(path: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=path, check=True, capture_output=True, text=True)


def init_project(target: Path, name: str) -> list[str]:
    """创建项目，返回要打印的信息行。目录已存在且非空时抛 InitError。"""
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise InitError(f"{target} 已存在且非空；已有项目请等 Phase 2 的 devkit adopt")
    target.mkdir(parents=True, exist_ok=True)
    root = target.resolve()
    today = date.today().isoformat()
    _copy_tree(resources.files("devkit") / "templates" / "project", root, name, today)
    for hook in sorted((root / "githooks").glob("*")):  # 所有 git 钩子都要可执行，否则 git 会跳过
        if hook.is_file():
            hook.chmod(0o755)
    vendor.vendor(root)
    if gen_adapters.main(["--root", str(root)]) != 0:
        raise InitError("生成适配文件失败")
    lines = [f"已创建项目 {name}：{root}"]
    if not _in_git_repo(root):
        _git(root, "init", "-b", "main")
        _git(root, "config", "core.hooksPath", "githooks")
        lines.append("已初始化 git 仓库（分支 main，core.hooksPath=githooks，未提交）")
    for rel in manifest.list_files(root):
        if manifest.classify(rel) == "merge":
            manifest.save_base(root, rel)
    manifest.write_manifest(root, __version__, {"name": name})
    total = sum(1 for f in root.rglob("*") if f.is_file() and ".git" not in f.relative_to(root).parts)
    lines.append(f"共 {total} 个文件，清单：.devkit/manifest.json")
    return [*lines, *NEXT_STEPS]
