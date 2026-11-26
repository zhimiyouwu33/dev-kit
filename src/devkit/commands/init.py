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
    p.add_argument("--lang", default=None, help="语言叠加层（可用语言见错误提示；不给则只用底座）")
    p.add_argument("--slug", default=None, help="项目标识（小写字母、数字、短横线；带 --lang 时默认由目录名推出）")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    try:
        lines = init_project(args.directory, args.name, args.lang, args.slug)
    except InitError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0
