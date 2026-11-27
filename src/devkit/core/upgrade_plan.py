"""devkit upgrade 的计划部分：按 ADR 0017 的处理表，逐个文件决定动作（只读，不写项目）。"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from devkit import __version__
from devkit.core import manifest, vendor
from devkit.core.engineering_index import A3_ENGINEERING, registered_index
from devkit.core.merge import merge3
from devkit.core.templates import materialize
from devkit.migrations import MIGRATIONS, Migration, select_migrations
from devkit.runtime import gen_adapters, upstream_skills

LEFTOVER = (".new", ".merge")
LABELS = {
    "create": "新建",
    "overwrite": "覆盖",
    "delete": "删除",
    "merge": "合并",
    "new": "写 .new（你改过，新版另存）",
    "conflict": "冲突，写 .merge（原文件不变）",
    "keep": "保留（新版已删除）",
}
MANUAL = ("new", "conflict")


class UpgradeError(Exception):
    """升级的前置条件不满足或生成失败。"""


@dataclass
class Action:
    rel: str
    kind: str  # create overwrite delete merge new conflict keep same gone
    data: bytes | None = None  # 要写入的内容（new/conflict 写到旁边的文件）
    record: str | None = None  # 要登记进清单的哈希；None 表示清单条目不变
    base: bytes | None = None  # 要保存的三方合并基线
    drop: bool = False  # 从清单移除


@dataclass
class Plan:
    root: Path
    template_dir: object
    new_version: str
    old_version: str
    options: dict
    created: str
    files: dict
    migrations: list[Migration] = field(default_factory=list)
    actions: list[Action] = field(default_factory=list)
    lang_root: object = None  # 测试用，默认 LANG_ROOT
    runtime_dir: Path | None = None

    @property
    def manual(self) -> bool:
        return any(a.kind in MANUAL for a in self.actions)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decide(rel: str, cls: str, new: bytes | None, cur: bytes | None, rec: str | None, base: bytes | None) -> Action:
    """单个文件的动作：new 新版内容，cur 当前内容，rec 清单哈希，base 三方合并基线（仅 merge 类）。"""
    is_merge = cls == "merge"
    if new is None:
        if rel == "toolkit/skills/engineering/SKILL.md" and rec == A3_ENGINEERING and cur is not None:
            # a3 的调度入口已由七个独立技能取代；只删除有安装基线且内容未改的原件。
            if base == cur and rec == sha(cur):
                return Action(rel, "delete", drop=True)
            raise UpgradeError(f"旧版技能 {rel} 有项目修改。请保存为已登记的项目技能，或备份并还原安装原件后重试")
        if cur is None:
            return Action(rel, "gone", drop=True)
        if cls == "scaffold":
            return Action(rel, "same")
        if cls == "managed" and sha(cur) == rec:
            return Action(rel, "delete", drop=True)
        return Action(rel, "keep")
    if cur is None:
        if rec is None or cls == "managed":
            return Action(rel, "create", new, sha(new), new if is_merge else None)
        return Action(rel, "same")  # 用户删掉了 scaffold/merge 文件，不再建回
    if cls == "scaffold":
        return Action(rel, "same")
    if cur == new:
        return Action(rel, "same", record=sha(new), base=new if is_merge else None)
    if (is_merge and base == cur) or (not is_merge and rec is not None and sha(cur) == rec):
        return Action(rel, "overwrite", new, sha(new), new if is_merge else None)
    if not is_merge:
        return Action(rel, "same") if sha(new) == rec else Action(rel, "new", new)
    if base is None:
        return Action(rel, "new", new)
    if new == base:
        return Action(rel, "same")
    merged, conflicts = merge3(cur, base, new)
    if conflicts == 0:
        return Action(rel, "merge", merged, sha(new), new)
    return Action(rel, "conflict", merged)


def _read(root: Path, rel: str) -> bytes | None:
    p = root / rel
    return p.read_bytes() if p.is_file() else None


def _effective(a: Action, cur: bytes | None) -> bytes | None:
    """动作执行后该文件在项目里的内容。"""
    if a.kind in ("create", "overwrite", "merge"):
        return a.data
    return None if a.kind in ("delete", "gone") else cur


def _generate(exp: Path, runtime_dir=None) -> None:
    if runtime_dir is None:
        vendor.vendor(exp)
    else:
        dest = exp / "toolkit/scripts"
        dest.mkdir(parents=True, exist_ok=True)
        for source in runtime_dir.glob("*.py"):
            if source.name != "__init__.py":
                (dest / source.name).write_bytes(source.read_bytes())
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        rc = gen_adapters.main(["--root", str(exp)])
    if rc != 0:
        raise UpgradeError("按升级后的内容生成适配文件失败：" + err.getvalue().strip())


def build_actions(plan: Plan) -> list[Action]:
    root, files = plan.root, plan.files
    name = plan.options.get("name", root.name)
    with tempfile.TemporaryDirectory() as tmp:
        exp = Path(tmp) / "exp"
        lang = plan.options.get("lang")
        materialize(
            exp,
            name,
            plan.created,
            lang,
            plan.options.get("slug"),
            base=plan.template_dir,
            lang_root=plan.lang_root,
        )
        tpl = manifest.tree_bytes(exp)
        paths = set(tpl) | set(files) | set(manifest.list_files(root))
        merge_paths = sorted(r for r in paths if manifest.classify(r) == "merge" and not r.endswith(LEFTOVER))
        actions = []
        for rel in merge_paths:
            cur = _read(root, rel)
            rec = files.get(rel, {}).get("sha256")
            a = decide(rel, "merge", tpl.get(rel), cur, rec, manifest.read_base(root, rel))
            actions.append(a)
            eff = _effective(a, cur)
            if eff is None:
                (exp / rel).unlink(missing_ok=True)
            else:
                (exp / rel).parent.mkdir(parents=True, exist_ok=True)
                (exp / rel).write_bytes(eff)
        _generate(exp, plan.runtime_dir)
        expected = manifest.tree_bytes(exp)
        register_docs = [a.rel for a in actions if a.rel == "docs/engineering.md" and a.kind == "create"]
        register_docs += [
            name
            for name in ("docs/manual/update.md", "docs/manual/continuity.md")
            if name in expected and name not in files and not (root / name).exists()
        ]
        for rel in sorted(set(expected) | set(files)):
            cls = manifest.classify(rel)
            if cls == "merge":
                continue
            rec = files.get(rel, {}).get("sha256")
            cur = _read(root, rel)
            if rel == "docs/INDEX.md" and cur is not None and rel in expected and register_docs:
                try:
                    updated = cur
                    for name in register_docs:
                        updated = registered_index(updated, expected[rel], name)
                except UnicodeDecodeError:
                    actions.append(Action(rel, "new", expected[rel]))
                else:
                    actions.append(Action(rel, "same") if updated == cur else Action(rel, "merge", updated))
            else:
                actions.append(decide(rel, cls, expected.get(rel), cur, rec, None))
    return sorted(actions, key=lambda a: a.rel)


def validate_writes(plan: Plan) -> None:
    """在计划、执行前分别核对写入位置，保留项目中无关的链接。"""
    manifest.project_path(plan.root, manifest.MANIFEST)
    manifest.project_path(plan.root, ".devkit/backup")
    known = upstream_skills.expected_dirs(Path(a.rel) for a in plan.actions)
    native = upstream_skills.expected_dirs(Path(a.rel) for a in plan.actions if a.kind not in ("gone", "keep"))
    changed = {
        directory
        for a in plan.actions
        if a.kind in ("create", "overwrite", "merge", "delete", "conflict", "new")
        if (directory := upstream_skills.skill_directory(Path(a.rel))) is not None
    }
    problems = upstream_skills.conflicts(plan.root, native | (known & changed))
    if problems:
        raise UpgradeError("；".join(problems) + "。保留项目技能时可停用对应上游技能后重试")
    suffix = {"conflict": ".merge", "new": ".new"}
    for a in plan.actions:
        if a.kind in ("create", "overwrite", "merge", "delete", "conflict", "new"):
            manifest.project_path(plan.root, a.rel + suffix.get(a.kind, ""))
        if a.base is not None:
            manifest.project_path(plan.root, f"{manifest.BASE_DIR}/{a.rel}")


def plan_upgrade(
    root: Path,
    template_dir: object = None,
    new_version: str | None = None,
    migrations: list[Migration] | None = None,
    lang_root: object = None,
    runtime_dir: Path | None = None,
) -> Plan:
    """读清单、渲染新版模板、得到每个文件的动作；不写项目。"""
    root = root.resolve()
    mf = manifest.project_path(root, manifest.MANIFEST)
    if not mf.is_file():
        raise UpgradeError(f"{root} 没有 .devkit/manifest.json；既有项目请用 devkit adopt")
    data = json.loads(mf.read_text(encoding="utf-8"))
    new_version = new_version or __version__
    old = data.get("template_version", data.get("devkit_version", "0"))
    try:
        selected = select_migrations(MIGRATIONS if migrations is None else migrations, old, new_version)
    except ValueError as exc:
        raise UpgradeError(str(exc)) from exc
    plan = Plan(
        root=root,
        template_dir=template_dir or resources.files("devkit") / "templates" / "project",
        new_version=new_version,
        old_version=old,
        options=data.get("options", {}),
        created=data["created"],
        files=data.get("files", {}),
        lang_root=lang_root,
        runtime_dir=runtime_dir,
        migrations=selected,
    )
    plan.actions = build_actions(plan)
    validate_writes(plan)
    return plan


def describe(plan: Plan) -> list[str]:
    """打印用的计划：每行一个动作与路径，最后汇总。"""
    lines = [f"迁移 {s} -> {t}" for s, t, _ in plan.migrations]
    shown = [a for a in plan.actions if a.kind in LABELS]
    lines += [f"{LABELS[a.kind]} {a.rel}" for a in shown]
    count = Counter(a.kind for a in shown)
    parts = "，".join(f"{LABELS[k].split('（')[0]} {n}" for k, n in count.items()) or "无变化"
    ver = f"版本 {plan.old_version} -> {plan.new_version}"
    lines.append(f"共 {len(shown)} 项动作（{parts}），迁移 {len(plan.migrations)} 个；{ver}")
    return lines
