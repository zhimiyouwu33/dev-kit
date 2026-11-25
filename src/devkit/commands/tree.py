"""devkit tree：由拆分树生成依赖图并检查拆分规则。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core.project import find_root
from devkit.runtime import tree_to_mermaid


def register(subparsers) -> None:
    p = subparsers.add_parser("tree", help="由 docs/architecture/tree.md 生成依赖图并检查拆分规则")
    p.add_argument("--root", type=Path, default=None, help="项目根目录，默认自动查找")
    p.add_argument("--check", action="store_true", help="只检查，不写文件")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = args.root or find_root()
    argv = ["--root", str(root)] + (["--check"] if args.check else [])
    return tree_to_mermaid.main(argv)
