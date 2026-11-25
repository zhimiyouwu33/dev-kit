"""devkit deps：检查依赖是否都登记在 docs/tech-stack.md。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core.project import find_root
from devkit.runtime import deps_check


def register(subparsers) -> None:
    p = subparsers.add_parser("deps", help="检查依赖是否已登记到技术台账")
    p.add_argument("--root", type=Path, default=None, help="项目根目录，默认自动查找")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    return deps_check.main(["--root", str(args.root or find_root())])
