"""devkit init：从内置模板创建新项目。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit.core.init import InitError, init_project


def register(subparsers) -> None:
    p = subparsers.add_parser("init", help="创建新项目")
    p.add_argument("directory", type=Path, help="新项目目录（不存在或为空）")
    p.add_argument("--name", required=True, help="项目名")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    try:
        lines = init_project(args.directory, args.name)
    except InitError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0
