"""devkit contracts check：检查契约版本与节点依赖。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core.project import find_root
from devkit.runtime import contracts_check


def register(subparsers) -> None:
    p = subparsers.add_parser("contracts", help="契约版本与依赖检查")
    sub = p.add_subparsers(dest="contracts_cmd", metavar="<动作>", required=True)
    c = sub.add_parser("check", help="检查契约版本、变更记录与节点依赖")
    c.add_argument("--root", type=Path, default=None, help="项目根目录，默认自动查找")
    c.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    return contracts_check.main(["--root", str(args.root or find_root())])
