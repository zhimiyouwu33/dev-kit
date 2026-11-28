"""按需导出、预览接入和查询上游技术资产。"""

import json
import sys
import zipfile
from pathlib import Path

from devkit.core import asset_package, asset_store
from devkit.runtime import intake_context


def register(subparsers):
    parser = subparsers.add_parser("asset", help=__doc__)
    parser.set_defaults(func=run)
    subs = parser.add_subparsers(dest="action", required=True)
    pack = subs.add_parser("pack", help="按共享文件清单导出可复验的 ZIP")
    pack.add_argument("descriptor", type=Path)
    pack.add_argument("output", type=Path)
    pack.add_argument("--parent", action="append", help="指定父修订，合并分叉时可重复")
    receive = subs.add_parser("receive", help="核对资产包并预览谱系，经确认后接入")
    receive.add_argument("archive", type=Path)
    receive.add_argument("--sha256", required=True)
    receive.add_argument("--apply", action="store_true")
    receive.add_argument("--keep-fork", action="store_true", help="允许并存同源分叉")
    show = subs.add_parser("show", help="列出本项目可用资产或核验并定位固定修订")
    show.add_argument("id", nargs="?")
    show.add_argument("revision", nargs="?")
    compare = subs.add_parser("compare", help="离线核验并比较两个资产修订的固定版本和成员")
    compare.add_argument("id")
    compare.add_argument("before")
    compare.add_argument("after")
    for sub in (receive, show, compare):
        sub.add_argument("--root", default=Path("."), type=Path)


def run(args):
    try:
        if args.action == "pack":
            result = asset_package.pack(args.descriptor, args.output, args.parent)
        else:
            ctx = intake_context.worktree_context(args.root)
            if args.action == "show":
                result = asset_store.show(ctx, args.id, args.revision)
            elif args.action == "compare":
                result = asset_store.compare(ctx, args.id, args.before, args.after)
            else:
                result = asset_store.receive(ctx, args.archive, args.sha256, apply=args.apply, keep_fork=args.keep_fork)
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        RuntimeError,
        RecursionError,
        EOFError,
        zipfile.BadZipFile,
    ) as exc:
        print(f"资产操作未完成：{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0
