"""devkit adopt：非破坏式接入已有项目，或用 --done 确认某文件已合并。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit.core.adopt import AdoptError, adopt_project, mark_done


def register(subparsers) -> None:
    p = subparsers.add_parser("adopt", help="接入已有项目（不修改任何已有文件）")
    p.add_argument("directory", nargs="?", type=Path, help="已有项目目录")
    p.add_argument("--name", help="项目名")
    p.add_argument("--done", metavar="路径", help="确认某个待合并文件已合并（相对项目根）")
    p.add_argument("--root", type=Path, default=Path("."), help="--done 使用的项目根（默认当前目录）")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    try:
        if args.done:
            lines = mark_done(args.root, args.done)
        elif args.directory is None or not args.name:
            raise AdoptError("用法：devkit adopt <目录> --name <项目名>，或 devkit adopt --done <路径> [--root]")
        else:
            lines = adopt_project(args.directory, args.name)
    except AdoptError as e:
        print(f"错误：{e}", file=sys.stderr)
        return 1
    for line in lines:
        print(line)
    return 0
