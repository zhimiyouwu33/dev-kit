"""devkit handoff <节点>：交接检查，通过则可评审。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core.project import find_root
from devkit.runtime import handoff_check


def register(subparsers) -> None:
    p = subparsers.add_parser("handoff", help="节点交接检查，满足则输出「可评审」")
    p.add_argument("node", help="modules/ 下的节点路径")
    p.add_argument("--root", type=Path, default=None, help="项目根目录，默认自动查找")
    p.add_argument("--base", default="main", help="对比 CHANGELOG 改动的基准分支，默认 main")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = args.root or find_root()
    return handoff_check.main([args.node, "--root", str(root), "--base", args.base])
