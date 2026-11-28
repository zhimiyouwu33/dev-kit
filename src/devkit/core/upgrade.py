"""devkit upgrade 的执行部分：备份、迁移、写文件、更新清单、运行检查。"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from devkit.core import manifest
from devkit.core.upgrade_plan import (
    Action,
    Plan,
    UpgradeError,
    build_actions,
    check_direction,
    describe,
    plan_upgrade,
    validate_writes,
)

__all__ = ["ApplyResult", "UpgradeError", "apply_upgrade", "describe", "plan_upgrade"]

BACKUP_DIR = ".devkit/backup"
REWRITE = ("overwrite", "merge", "delete")


@dataclass
class ApplyResult:
    lines: list[str] = field(default_factory=list)
    manual: bool = False  # 产生了 .new 或 .merge，需要人工处理
    checks_ok: bool = True
    backup: Path | None = None


def _backup(root: Path, rels: list[str]) -> Path | None:
    existing = [r for r in rels if (root / r).is_file()]
    if not existing:
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest, n = root / BACKUP_DIR / stamp, 1
    while dest.exists():
        n += 1
        dest = root / BACKUP_DIR / f"{stamp}-{n}"
    for rel in existing:
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        (dest / rel).write_bytes((root / rel).read_bytes())
    return dest


def _write(root: Path, rel: str, data: bytes) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    if rel.startswith("githooks/"):
        p.chmod(0o755)


def _execute(root: Path, a: Action) -> None:
    if a.kind in ("create", "overwrite", "merge"):
        _write(root, a.rel, a.data)
    elif a.kind == "delete":
        (root / a.rel).unlink(missing_ok=True)
    elif a.kind == "new":
        _write(root, a.rel + ".new", a.data)
    elif a.kind == "conflict":
        _write(root, a.rel + ".merge", a.data)
    if a.base is not None:
        dest = root / manifest.BASE_DIR / a.rel
        if not dest.is_file() or dest.read_bytes() != a.base:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(a.base)


def manifest_result(plan: Plan, source: dict | None) -> dict:
    files = dict(plan.files)
    for a in plan.actions:
        if a.drop:
            files.pop(a.rel, None)
        elif a.record is not None:
            cls = "project-role" if manifest.owned_role(a.rel, files.get(a.rel, {})) else manifest.classify(a.rel)
            files[a.rel] = {"class": cls, "sha256": a.record}
    path = plan.root / manifest.MANIFEST
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(
        devkit_version=plan.new_version,
        template_version=plan.new_version,
        files=dict(sorted(files.items())),
    )
    if source is not None:
        data["update_source"] = source
    else:
        data.pop("update_source", None)
    return data


def _check(root: Path, label: str, *args: str) -> tuple[bool, list[str]]:
    r = subprocess.run([sys.executable, "-B", *args], cwd=root, text=True, capture_output=True)
    if r.returncode == 0:
        return True, [f"检查通过：{label}"]
    detail = [f"  {x}" for x in (r.stdout + r.stderr).strip().splitlines()[:15]]
    return False, [f"检查未通过：{label}", *detail]


def apply_upgrade(plan: Plan, *, source: dict | None = None, external_backup: bool = False) -> ApplyResult:
    """备份、迁移、执行动作、更新清单，最后运行 docs_lint 与 gen_adapters --check。"""
    root = plan.root
    mf = manifest.project_path(root, manifest.MANIFEST)
    current = check_direction(json.loads(mf.read_text()), plan.new_version)
    if current != plan.old_version:
        raise UpgradeError("模板版本在计划后变化，请重新预览")
    validate_writes(plan)
    res = ApplyResult()
    if plan.migrations:
        # 迁移可能改任何已登记文件，先整体备份；迁移后按新状态重新计算动作
        if not external_backup:
            res.backup = _backup(root, sorted(plan.files))
        for start, target, fn in plan.migrations:
            fn(root)
            res.lines.append(f"已执行迁移 {start} -> {target}")
        plan.actions = build_actions(plan)
        validate_writes(plan)
    touched = [a.rel for a in plan.actions if a.kind in REWRITE]
    if not external_backup:
        res.backup = _backup(root, touched) or res.backup
    for a in plan.actions:
        _execute(root, a)
    data = manifest_result(plan, source)
    if json.loads(mf.read_text()) != data:
        mf.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    res.manual = plan.manual
    if res.backup:
        res.lines.append(f"已备份到 {res.backup.relative_to(root).as_posix()}")
    ok1, l1 = _check(root, "docs_lint", "toolkit/scripts/docs_lint.py")
    ok2, l2 = _check(root, "gen_adapters --check", "toolkit/scripts/gen_adapters.py", "--check")
    res.checks_ok = ok1 and ok2
    res.lines += l1 + l2
    return res
