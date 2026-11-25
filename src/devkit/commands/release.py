"""devkit release：验收通过后写 release.lock、提交并打 tag；没有 --yes 只打印计划。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core import release
from devkit.core.project import find_root


def register(subparsers) -> None:
    p = subparsers.add_parser("release", help="发布：验收、写 release.lock、提交并打 tag（需 --yes 确认）")
    p.add_argument("version", help="发布版本 X.Y.Z")
    p.add_argument("--nodes", default=None, help="节点版本覆盖，如 domains/todo=0.2.0,shells/cli=0.2.0")
    p.add_argument("--yes", action="store_true", help="人工已确认计划，才真正执行")
    p.add_argument("--root", type=Path, default=None, help="项目根目录，默认自动查找")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    return release.release(args.root or find_root(), args.version, args.nodes, args.yes)
