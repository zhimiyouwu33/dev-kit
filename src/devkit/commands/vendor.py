"""devkit vendor：把运行时脚本复制进项目 toolkit/scripts/；--check 只比对。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit.core import vendor as core
from devkit.core.project import find_root
from devkit.core.upgrade_plan import check_writer_version


def register(subparsers) -> None:
    p = subparsers.add_parser("vendor", help="把运行时脚本复制到项目 toolkit/scripts/")
    p.add_argument("--root", type=Path, default=None, help="项目根目录（默认自动查找）")
    p.add_argument("--check", action="store_true", help="只检查副本是否与包内一致")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = (args.root or find_root()).resolve()
    if not args.check:
        try:
            check_writer_version(root)
        except (ValueError, OSError) as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 1
        for rel in core.vendor(root):
            print(f"写入 {rel}")
        return 0
    report = core.check(root)
    for name in report.missing:
        print(f"缺失：toolkit/scripts/{name}", file=sys.stderr)
    for name in report.differ:
        print(f"与包内不同：toolkit/scripts/{name}", file=sys.stderr)
    for name in report.extra:
        print(f"提示：toolkit/scripts/{name} 不属于运行时（不会删除）")
    if report.ok:
        print("运行时副本是最新的")
        return 0
    try:
        check_writer_version(root)
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
    else:
        print("运行时副本过期；运行 devkit vendor 更新", file=sys.stderr)
    return 1
