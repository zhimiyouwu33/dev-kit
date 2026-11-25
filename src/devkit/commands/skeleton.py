"""devkit skeleton：骨架检查，通过时打 tag 供 spawn 的门禁识别。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core import skeleton
from devkit.core.project import find_root


def register(subparsers) -> None:
    p = subparsers.add_parser("skeleton", help="骨架门禁：check 在当前提交跑全部检查，通过则打 skeleton/<短提交号> tag")
    sub = p.add_subparsers(dest="action", metavar="<动作>", required=True)
    c = sub.add_parser("check", help="工作区干净时运行测试、文档检查、tree 检查，全部通过则打 tag")
    c.add_argument("--root", type=Path, default=None, help="项目根目录（默认自动查找）")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    return skeleton.check((args.root or find_root()).resolve())
