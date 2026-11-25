"""devkit rollback：按节点前进式回退（ADR 0010）；没有 --yes 只打印计划。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core import rollback
from devkit.core.project import find_root


def register(subparsers) -> None:
    p = subparsers.add_parser("rollback", help="按节点回退：算依赖闭包、恢复、验收、合并并发新补丁版本（需 --yes）")
    p.add_argument("node", help="要回退的节点路径，如 domains/todo")
    p.add_argument("--to", required=True, dest="to", help="目标节点版本 X.Y.Z")
    p.add_argument("--with", default=None, dest="with_nodes", help="一起回退的节点，逗号分隔")
    p.add_argument("--yes", action="store_true", help="人工已确认计划，才真正执行")
    p.add_argument("--root", type=Path, default=None, help="项目根目录，默认自动查找")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    return rollback.rollback(args.root or find_root(), args.node, args.to, args.with_nodes, args.yes)
