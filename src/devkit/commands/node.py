"""devkit node：新增节点（复制模板、登记拆分树与索引）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit.core import nodes
from devkit.core.project import find_root


def register(subparsers) -> None:
    p = subparsers.add_parser("node", help="管理节点：add 新增节点")
    sub = p.add_subparsers(dest="action", metavar="<动作>", required=True)
    a = sub.add_parser("add", help="由 modules/_node-template 新增节点并登记")
    a.add_argument("path", help="节点路径，如 domains/billing")
    a.add_argument("--type", required=True, choices=nodes.TYPES, dest="node_type", help="节点类型")
    a.add_argument("--deps", default="", help="依赖的节点，逗号分隔，写入拆分树")
    a.add_argument("--desc", default="", help="职责，一句话")
    a.add_argument(
        "--uses",
        nargs="+",
        action="extend",
        default=[],
        metavar="契约名^X.Y",
        help="依赖的契约及最低版本，写入 SPEC；可写多个，也可重复给出",
    )
    a.add_argument("--root", type=Path, default=None, help="项目根目录（默认自动查找）")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = (args.root or find_root()).resolve()
    deps = [d.strip() for d in args.deps.replace("，", ",").split(",") if d.strip()]
    try:
        result = nodes.add_node(root, args.path.strip("/"), args.node_type, deps, args.desc, args.uses)
    except nodes.NodeError as e:
        print(f"E {e}", file=sys.stderr)
        return 1
    failed = result.failed
    for note in result.notes:
        print(note)
    print(f"已新增节点 {args.path}：modules/{args.path}，并登记到 {nodes.TREE} 与 {nodes.INDEX}")
    if failed:
        print(f"E 检查未通过：{'、'.join(failed)}（不回滚，请按上面的输出修复）", file=sys.stderr)
        return 1
    print("tree 检查与文档检查通过；下一步填写 spec/SPEC.md，并把 tree.md 状态改回待确认")
    return 0
