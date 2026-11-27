"""devkit upgrade：把项目升级到当前 devkit 自带的模板版本。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit.core.manifest import UnsafeProjectPath
from devkit.core.merge import MergeError
from devkit.core.project import find_root
from devkit.core.upgrade import UpgradeError, apply_upgrade, describe, plan_upgrade


def register(subparsers) -> None:
    p = subparsers.add_parser("upgrade", help="升级项目的模板文件（不覆盖你改过的内容）")
    p.add_argument("--root", type=Path, default=None, help="项目根目录（默认自动查找）")
    p.add_argument("--dry-run", action="store_true", help="只打印计划，不写任何文件")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = (args.root or find_root()).resolve()
    try:
        plan = plan_upgrade(root)
    except (UpgradeError, MergeError, UnsafeProjectPath) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    for line in describe(plan):
        print(line)
    if args.dry_run:
        return 1 if plan.manual else 0
    try:
        res = apply_upgrade(plan)
    except (UpgradeError, MergeError, UnsafeProjectPath) as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    for line in res.lines:
        print(line)
    if res.manual:
        print("需要人工处理：对比 .new / .merge 文件，处理后删除（提交前检查会拦截）", file=sys.stderr)
    if not res.checks_ok:
        print("检查未通过。修复后重新运行 upgrade，区域同步须等待检查通过。", file=sys.stderr)
    return int(res.manual or not res.checks_ok)
