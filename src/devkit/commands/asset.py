"""按需导出、预览接入和查询上游技术资产。"""

import json
import sys
import zipfile
from pathlib import Path

from devkit.core import asset_docs, asset_index, asset_package, asset_store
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
    receive.add_argument("--transfer", help="维护人改变时由接收项目写者记录已核准的交接依据")
    show = subs.add_parser("show", help="列出本项目可用资产或核验并定位固定修订")
    show.add_argument("id", nargs="?")
    show.add_argument("revision", nargs="?", help="提供修订时逐件校验整个包；日常定位只传 id")
    compare = subs.add_parser("compare", help="离线核验并比较两个资产修订的固定版本和成员")
    compare.add_argument("id")
    compare.add_argument("before")
    compare.add_argument("after")
    sync = subs.add_parser("sync", help="从固定官方 Git 提交同步白名单文档及索引")
    sync.add_argument("repository", type=Path)
    sync.add_argument("output", type=Path)
    sync.add_argument("--upstream", required=True, help="与本地 origin 相符的官方 HTTPS URL")
    sync.add_argument("--commit", required=True, help="完整 Git 提交号")
    sync.add_argument("--path", action="append", required=True, help="官方文件或目录，可用 PATH=.md,.py 限定类型")
    sync.add_argument("--extension", action="append", required=True, help="允许的普通文档扩展名，可重复")
    sync.add_argument("--snapshot", type=Path, help="可选源码快照，每个读取的文件仍按 Git 对象验证")
    sync.add_argument("--previous", type=Path, help="可复用的旧同步输出或已接收修订目录")
    sync.add_argument("--previous-commit", help="旧目录有多个索引时指定完整提交号")
    find = subs.add_parser("find", help="离线检索固定版本并核对命中原件")
    find.add_argument("id")
    find.add_argument("revision")
    find.add_argument("version", help="使用 show ID 所列 versions 中的精确标签")
    find.add_argument("query")
    find.add_argument("--limit", type=int, default=5)
    for sub in (receive, show, compare, find):
        sub.add_argument("--root", default=Path("."), type=Path)


def run(args):
    try:
        if args.action == "pack":
            result = asset_package.pack(args.descriptor, args.output, args.parent)
        elif args.action == "sync":
            result = asset_docs.sync(
                args.repository,
                args.output,
                args.upstream,
                args.commit,
                args.path,
                args.extension,
                snapshot=args.snapshot,
                previous=args.previous,
                prior_commit=args.previous_commit,
            )
        else:
            ctx = intake_context.worktree_context(args.root)
            if args.action == "show":
                result = asset_store.show(ctx, args.id, args.revision)
            elif args.action == "compare":
                result = asset_store.compare(ctx, args.id, args.before, args.after)
            elif args.action == "find":
                folder = asset_store.selected(ctx, args.id)
                result = asset_index.find(folder, args.id, args.revision, args.version, args.query, args.limit)
            else:
                result = asset_store.receive(
                    ctx, args.archive, args.sha256, apply=args.apply, keep_fork=args.keep_fork, transfer=args.transfer
                )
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
