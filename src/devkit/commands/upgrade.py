"""devkit upgrade：在明确的工作区应用当前程序的模板，保留可验证的恢复回执。"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from devkit.core import upgrade_worker
from devkit.core.manifest import MANIFEST
from devkit.core.merge import MergeError
from devkit.core.project import find_root
from devkit.core.project_program import current_source
from devkit.core.update_journal import Receipt
from devkit.core.update_regions import checkout_identity, checkout_lock, require_local_writer
from devkit.core.upgrade import UpgradeError, apply_upgrade, describe, manifest_result, plan_upgrade
from devkit.core.upgrade_actions import action_summary, navigation_summary


def register(subparsers) -> None:
    p = subparsers.add_parser("upgrade", help="升级当前工作区的模板文件，保留业务修改")
    p.add_argument("--root", type=Path, default=None, help="局部项目根目录（默认自动查找）")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="只打印计划，不写任何文件")
    mode.add_argument("--apply", action="store_true", help="展示局部计划并询问一次确认")
    p.set_defaults(func=run)


def execute(args) -> int:
    # Inspect the running program, not a potentially unrelated PATH entry.

    root = (args.root or find_root()).resolve()
    identity = checkout_identity(root)
    plan = plan_upgrade(root)
    preview = upgrade_worker.describe(plan)
    source = current_source()
    manifest_before = json.loads((root / MANIFEST).read_text())
    manifest_after = manifest_result(plan, source)
    changes = bool(preview["writes"] or plan.migrations or manifest_before != manifest_after)
    for line in describe(plan):
        print(line)
    print(action_summary(preview["counts"]))
    for line in navigation_summary(preview["navigation"]):
        print(line)
    print(f"局部模板目标 {plan.new_version}，安装来源 {source or '未知'}")
    if manifest_before != manifest_after:
        print(f"计划写入项目清单 {MANIFEST}，包含版本、来源或文件登记变更")
    if args.dry_run:
        return int(plan.manual)
    if changes:
        require_local_writer(identity)
        if plan.migrations:
            raise UpgradeError("该候选含未声明完整写域的迁移，无法建立局部模板恢复回执")
        if args.apply and input("执行以上局部计划？[y/N] ").strip().lower() not in {"y", "yes"}:
            return 0
    with checkout_lock(root, identity):
        if checkout_identity(root) != identity or current_source() != source:
            raise UpgradeError("工作区、写者或程序来源在计划后变化，请重新预览")
        fresh = plan_upgrade(root)
        if upgrade_worker.describe(fresh) != preview or checkout_identity(root) != identity:
            raise UpgradeError("模板计划或写权已变化，请重新预览")
        receipt = None
        if changes:
            receipt = Receipt.create(
                scope="local-template", root=str(root), checkout=identity, version=fresh.new_version, source=source
            )
            records = receipt.backup(root, sorted(set(preview["writes"]) | {MANIFEST}))
        try:
            result = apply_upgrade(fresh, source=source, external_backup=True)
        finally:
            if receipt:
                receipt.after(root, records)
        if receipt:
            receipt.stage("模板检查", details=result.lines, manual=result.manual, checks_ok=result.checks_ok)
            print(f"显式恢复预览：devkit update --restore-template {receipt.path} --root {root}")
    for line in result.lines:
        print(line)
    print(
        "AGENTS.md、区域指引与自有手册由项目维护，可与同版本临时 init 的说明对照合入。"
        "宿主角色和技能请在新会话核实，并运行项目专用 CLI 的 doctor。"
    )
    if not result.manual and result.checks_ok:
        print("已采用日常入口时，请从控制槽用 entry select 核对并切换绑定，再在新终端检查版本和 doctor。")
    if result.manual:
        print("需要人工处理：对比 .new / .merge 文件，处理后删除（提交前检查会拦截）", file=sys.stderr)
    if not result.checks_ok:
        print("检查未通过。修复后重新运行 upgrade，区域同步须等待检查通过。", file=sys.stderr)
    return int(result.manual or not result.checks_ok)


def run(args: argparse.Namespace) -> int:
    try:
        return execute(args)
    except (OSError, ValueError, UpgradeError, MergeError, subprocess.SubprocessError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
