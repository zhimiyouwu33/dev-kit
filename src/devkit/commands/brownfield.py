"""存量项目接管入口。"""

import argparse
import sys
from pathlib import Path

from devkit.core import brownfield as bf


def register(subparsers):
    parser = subparsers.add_parser("brownfield", help="隔离接管存量 Git 项目，核验基线与联合候选")
    parser.set_defaults(func=run)
    subs = parser.add_subparsers(dest="action", required=True)
    start = subs.add_parser("start", help="保全本地可达提交并建立独立副本；清点未提交状态")
    start.add_argument("source", type=Path)
    start.add_argument("destination", type=Path)
    start.add_argument("--revision", default="HEAD")
    for name in ("status", "refresh", "approve", "verify", "candidate", "promote"):
        sub = subs.add_parser(name)
        sub.add_argument("--root", type=Path, default=Path("."))
        if name == "approve":
            sub.add_argument("--blueprint", default=bf.BLUEPRINT)
            sub.add_argument("--scope", required=True, help="实际产品旅程测试目录或文件")
            sub.add_argument("--decision", required=True, help="负责人的明确批准依据")
        elif name == "refresh":
            sub.add_argument("ledger", type=Path)
        elif name == "candidate":
            sub.add_argument("destination", type=Path)
            sub.add_argument("--base", required=True)
            sub.add_argument("--close", help="仅以完整联合候选结算指定父旅程")
            sub.add_argument("--select", action="append", required=True, metavar="NODE=REV")
        elif name == "promote":
            sub.add_argument("revision")
            sub.add_argument("--yes", action="store_true")


def run(args: argparse.Namespace):
    try:
        if args.action == "start":
            bf.start(args.source, args.destination, args.revision)
            return 0
        root = args.root.resolve()
        if root != Path(bf.git(root, "rev-parse", "--show-toplevel")).resolve():
            raise ValueError("--root 需要指向接管仓库根目录")
        if args.action == "status":
            bf.status(root)
        elif args.action == "refresh":
            bf.refresh(root, args.ledger)
        elif args.action == "approve":
            bf.approve(root, args.blueprint, args.scope, args.decision)
        elif args.action == "verify":
            bf.verify(root)
        else:
            from devkit.core import brownfield_candidate as candidate

            if args.action == "candidate":
                candidate.create(root, args.destination, args.base, args.select, args.close)
            else:
                candidate.promote(root, args.revision, args.yes)
    except (OSError, ValueError, KeyError) as exc:
        print(f"接管受阻：{exc}", file=sys.stderr)
        return 1
    return 0
