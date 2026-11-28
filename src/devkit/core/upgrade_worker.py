"""Run in the pinned candidate interpreter, including candidates predating 'update'."""

import hashlib
import json
import sys
from pathlib import Path

from devkit.core.upgrade import apply_upgrade, plan_upgrade


def safe(root, name):
    relative = Path(name)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise ValueError(f"升级清单含不安全路径 {name}")
    path = root
    for part in relative.parts:
        path /= part
        if path.is_symlink():
            raise ValueError(f"升级路径经过符号链接 {name}")
    return path


def guard_inputs(root):
    manifest = safe(root, ".devkit/manifest.json")
    safe(root, ".devkit/backup")
    safe(root, ".devkit/base")
    for rel in json.loads(manifest.read_text())["files"]:
        safe(root, rel)
        safe(root, ".devkit/base/" + rel)


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def describe(plan):
    generated = {}
    records = {}
    counts = {}
    writes = set()
    expected = {}
    categories = {"规则": [], "工具": [], "项目": []}
    for action in plan.actions:
        counts[action.kind] = counts.get(action.kind, 0) + 1
        rel = action.rel
        p = safe(plan.root, rel)
        safe(plan.root, ".devkit/base/" + rel)
        before = fingerprint(p)
        after = hashlib.sha256(action.data).hexdigest() if action.data is not None else None
        records[rel] = [action.kind, before, after, action.record, fingerprint(plan.root / ".devkit/base" / rel)]
        for pending in (p.with_name(p.name + ".new"), p.with_name(p.name + ".merge")):
            safe(plan.root, pending.relative_to(plan.root))
            if pending.is_file():
                raise ValueError(f"请先核对上次人工项 {pending.relative_to(plan.root)}")
        if action.kind in {"create", "overwrite", "merge", "delete", "new", "conflict"}:
            suffix = {"new": ".new", "conflict": ".merge"}.get(action.kind, "")
            if suffix and (plan.root / (rel + suffix)).exists():
                raise ValueError(f"请先核对上次人工项 {rel + suffix}")
            writes.add(rel + suffix)
            expected[rel + suffix] = after
            group = (
                "规则"
                if rel.startswith(("docs/engineering", "docs/architecture/", "contracts/"))
                else ("工具" if rel.startswith(("toolkit/", ".agents/", ".claude/", "githooks/")) else "项目")
            )
            categories[group].append(rel)
        if rel == "toolkit/generated/codex-hooks.json" or rel.startswith("toolkit/generated/codex-agents/"):
            if action.kind in {"create", "overwrite", "merge"}:
                generated[rel] = action.data.decode()
            elif p.is_file() and action.kind not in {"delete", "gone"}:
                generated[rel] = p.read_text()
        if action.base is not None:
            name = ".devkit/base/" + rel
            if fingerprint(plan.root / name) != hashlib.sha256(action.base).hexdigest():
                writes.add(name)
                expected[name] = hashlib.sha256(action.base).hexdigest()
    if plan.migrations:
        writes.update(plan.files)
    records[".devkit/manifest.json"] = fingerprint(plan.root / ".devkit/manifest.json")
    signature = hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest()
    return {
        "counts": counts,
        "navigation": [a.navigation for a in plan.actions if getattr(a, "navigation", None)],
        "generated": generated,
        "digest": signature,
        "writes": sorted(writes),
        "expected": expected,
        "impact": categories,
        "manual": plan.manual,
        "migrations": bool(plan.migrations),
        "from": plan.old_version,
        "to": plan.new_version,
    }


def main():
    mode, folder, *args = sys.argv[1:]
    root = Path(folder)
    guard_inputs(root)
    plan = plan_upgrade(root)
    if plan.migrations:
        raise ValueError("该候选含迁移函数，须先核实其完整写域后再执行项目升级")
    report = describe(plan)
    if mode == "apply":
        if report["digest"] != args[0]:
            raise ValueError("模板计划已变化，请重新预览")
        result = apply_upgrade(plan)
        report.update(manual=result.manual, checks_ok=result.checks_ok, details=result.lines)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
