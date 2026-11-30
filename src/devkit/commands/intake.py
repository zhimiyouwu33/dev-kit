"""盘点、收存并按现有地区写权发布资料。"""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

from devkit.core import intake_publication
from devkit.runtime import intake_context, intake_queue, intake_read, intake_records, intake_store, receive_zip


def register(subparsers):
    parser = subparsers.add_parser("intake", help="盘点投递、保全原件、分类和发布摘要")
    parser.add_argument("--root", type=Path, default=Path("."), help="项目中的实际位置，默认当前目录")
    parser.set_defaults(func=run)
    actions = parser.add_subparsers(dest="action", required=True)
    scan = actions.add_parser("scan", help="只读盘点当前区域投递与待修索引")
    scan.add_argument("path", type=Path, nargs="?")
    page = actions.add_parser("read", help="分页查看固定来源成员或 UTF-8 原文")
    page.add_argument("source")
    page.add_argument("--member", help="精确成员名；省略时列出一页清单")
    page.add_argument("--offset", type=int, default=0, help="上一页的 next_offset")
    page.add_argument("--limit", type=int, help="成员数（至多 64）或字节数（至多 16384）")
    receive = actions.add_parser("receive", help="按当前写权私有归档一个来源")
    receive.add_argument("path", type=Path)
    for name, description in (
        ("show", "查看当前权限域里的原件、分类与发布回执"),
        ("verify", "核验原件和清单，或导出到新位置"),
        ("classify", "私有登记当前来源的分类和未读范围"),
        ("publish", "按明确计划发布当前区域的共享摘要"),
        ("resume", "复核写权后续做当前区域的未完成发布"),
    ):
        sub = actions.add_parser(name, help=description)
        if name == "verify":
            # argparse 3.12 and 3.14 render a mixed positional/option group differently.
            sub.usage = "%(prog)s [-h] (source [--output OUTPUT] [--owner OWNER] | --legacy ARCHIVE/SHA)"
            valid = sub.add_mutually_exclusive_group(required=True)
            valid.add_argument("source", nargs="?")
            valid.add_argument("--legacy", type=Path, metavar="ARCHIVE/SHA")
            sub.add_argument("--output", type=Path)
        else:
            sub.add_argument("source")
        if name in {"classify", "publish"}:
            sub.add_argument("--file", type=Path, required=True, help="私有 JSON 计划文件")
        if name == "resume":
            sub.add_argument("--topic", help="指定要续做的专题，省略时续做当前来源的全部专题")
        if name in {"classify", "publish", "resume", "verify"}:
            sub.add_argument("--owner", help="额外交叉核验当前会话身份")
    receive.add_argument("--owner", help="额外交叉核验当前会话身份")


def dispatch(args):
    if args.action == "verify" and args.legacy:
        if args.output or args.owner:
            raise ValueError("旧版归档校验仅核对原清单")
        receipt = receive_zip.verify_legacy(intake_context.absolute(args.legacy))
        return {**receipt, "verified": True}
    context = intake_context.worktree_context(args.root)
    if args.action == "scan":
        return intake_queue.scan(context, args.path)
    if args.action == "read":
        return intake_read.page(context, args.source, args.member, args.offset, args.limit)
    if args.action == "receive":
        receipt = intake_store.receive(context, args.path, args.owner)
        return {
            "design_intake_hint": (
                "用户已要求“登记这一步”或登记整包设计时，当前步为资料接收 S0；直接用本回执 id 填 s0.toml 的 "
                "[[sources]].intake。classify、publish 均非前置。inputs 引用本次收件说明，标出缺件、冲突及审核人。"
                "仅提交本次材料，用 devkit design readiness 读回 S0 needs-review。若只问看看资料，止于盘点。"
            ),
            **receipt,
        }
    if args.action == "show":
        return intake_publication.describe(context, intake_records.source_record(context, args.source))
    if args.action == "verify":
        if args.output:
            with intake_records.lock_context(context, args.owner) as active:
                return intake_store.verify(active, args.source, args.output)
        return intake_store.verify(context, args.source, args.output)
    if args.action == "resume":
        return intake_publication.publish(context, args.source, None, args.owner, topic=args.topic)
    context.authority(args.owner)
    plan = intake_records.read(intake_context.absolute(args.file))
    if args.action == "publish":
        return intake_publication.publish(context, args.source, plan, args.owner)
    return intake_publication.classify(context, args.source, plan, args.owner)


def run(args):
    try:
        result = dispatch(args)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RecursionError,
        RuntimeError,
        zipfile.BadZipFile,
        subprocess.SubprocessError,
    ) as exc:
        print(f"收件操作未完成：{exc}", file=sys.stderr)
        return 1
    # Keep the natural-language guidance readable at the terminal. Surrogates in OS paths
    # remain legitimate JSON escapes; scripts parsing a receipt see the same field values.
    output = json.dumps(result, ensure_ascii=args.action != "receive", indent=2)
    print(output.encode("utf-8", errors="backslashreplace").decode("utf-8"))
    return 0
