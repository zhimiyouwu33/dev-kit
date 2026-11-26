"""在本机记录反馈，独立整理，经授权发送到指定的 GitHub 仓库。"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from devkit.core import feedback_agent
from devkit.core.feedback_send import preview, send, validate_repo
from devkit.core.feedback_store import Store

OWNERS = ("kit", "project", "unknown")
KINDS = ("bug", "idea")


def register(subparsers):
    p = subparsers.add_parser("feedback", help="本地记录反馈、独立整理、预览并提交 Issue")
    p.add_argument("--root", type=Path, default=Path("."), help="来源项目，默认当前目录")
    p.set_defaults(func=run)
    subs = p.add_subparsers(dest="action", required=True)
    add = subs.add_parser("record", help="保存原始反馈，立即返回编号")
    add.add_argument("description", help="单条反馈，传 - 从标准输入读取")
    add.add_argument("--owner", choices=OWNERS, default="unknown")
    add.add_argument("--kind", choices=KINDS, default="idea")
    add.add_argument("--assist", action="store_true", help="另开独立进程整理，本命令立即返回")
    subs.add_parser("list", help="列出当前项目的记录")
    for name, help_text in {
        "show": "查看私有原文、状态和助手建议",
        "assist": "在新的 Codex 会话整理这一条反馈",
        "preview": "显示要提交的仓库、正文和批准指纹",
        "export": "向标准输出导出可共享 Markdown",
        "prepare": "选择目标并准备待发送正文",
        "send": "按预览指纹批准发送或查询已有回执",
    }.items():
        sub = subs.add_parser(name, help=help_text)
        sub.add_argument("id")
        if name == "prepare":
            sub.add_argument("--repo", required=True)
            sub.add_argument("--owner", required=True, choices=("kit", "project"))
            sub.add_argument("--title")
            sub.add_argument("--suggestion", action="store_true", help="预览独立会话整理好的标题和摘要")
            sub.add_argument("--body", help="可共享正文，传 - 从标准输入读取")
            sub.add_argument("--shareable", action="store_true", help="允许匹配的项目政策发送这份摘要")
        elif name == "send":
            sub.add_argument("--approve", required=True, help="最近一次预览显示的完整指纹")
    policy = subs.add_parser("policy", help="查看、开启或关闭当前项目的自动发送")
    policy.add_argument("mode", choices=("show", "allow", "off"))
    policy.add_argument("--repo")
    policy.add_argument("--kind", choices=KINDS)


def contents(text):
    return sys.stdin.read() if text == "-" else text


def run_assist(store, ident):
    record = store.load(ident)
    try:
        result = feedback_agent.suggest(record)
    except (KeyError, OSError, ValueError, subprocess.TimeoutExpired):
        with store.lock():
            current = store.load(ident)
            current["assistant_status"] = "failed"
            store.save(current)
        raise
    with store.lock():
        current = store.load(ident)
        current.update(suggestion=result, assistant_status="ready")
        store.save(current)
    print(ident, "草稿建议已就绪，使用 show 查看")


def record_feedback(store, args):
    record = store.add(contents(args.description), args.owner, args.kind, pending=args.assist)
    print(record["id"], flush=True)
    if args.assist:
        # zipapp 也要在只有系统 Python 的环境中启动同一份 Kit。
        entry = [str(Path(sys.argv[0]).resolve())] if sys.argv[0].endswith(".pyz") else ["-m", "devkit"]
        subprocess.Popen(
            [sys.executable, "-I", *entry, "feedback", "--root", str(args.root.resolve()), "assist", record["id"]],
            cwd=store.directory,
            env={**feedback_agent.agent_env(Path.home()), "XDG_STATE_HOME": str(store.directory.parents[2])},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )


def configure(store, args):
    if args.mode == "off":
        store.configure({})
    elif args.mode == "allow":
        if not args.repo or not args.kind:
            raise ValueError("预授权须明确 --repo 和 --kind")
        store.configure(
            dict(repo=validate_repo(args.repo), kind=args.kind, owner="kit", project=store.project_identity)
        )
    print(json.dumps(store.policy(), ensure_ascii=False))


def simple_summary(text):
    # 自动通道只接受短、单行的可共享文字。复杂材料交回逐单预览。
    if re.search(r"[{}@]|(?:^|\s)(?:TRACE|DEBUG|INFO|WARN(?:ING)?|ERROR|FATAL)(?:$|[\s:])|\b\w+=[^ ]+", text):
        return False
    return len(text) <= 500 and not re.search(
        r"[\x00-\x1f\x7f/\\`]|(?:token|password|secret|bearer|gh[opsu]_|github_pat_|sk-|traceback|密钥|口令)",
        text,
        re.I,
    )


def dispatch(store, args):
    if args.action == "list":
        for path in sorted(store.directory.glob("*.md")):
            record = store.load(path.stem)
            print(path.stem, record["owner"], record["state"], record.get("url", ""))
        return
    if args.action == "policy":
        configure(store, args)
        return
    r = store.load(args.id)
    if args.action == "show":
        print(store.path(args.id).read_text())
        return
    if args.action == "prepare":
        if args.suggestion:
            if args.title or args.body or args.shareable:
                raise ValueError("助手草稿请先预览，再逐单批准")
            suggestion = r.get("suggestion")
            if not suggestion:
                raise ValueError("请先运行 assist 生成草稿建议")
            title, body = suggestion["title"], suggestion["summary"]
        else:
            if not args.title or not args.body:
                raise ValueError("请提供 --title 和 --body，或使用 --suggestion")
            title, body = args.title, contents(args.body)
        prepared = dict(owner=args.owner, repo=validate_repo(args.repo), share_title=title, share_body=body)
        if r["state"] != "draft" and any(r.get(key) != value for key, value in prepared.items()):
            raise ValueError("已有发送记录，请使用原预览核对回执")
        r.update(prepared)
    if not r.get("repo"):
        raise ValueError("请先用 prepare 指定目标和可共享内容")
    title, body, digest = preview(r, r["repo"])
    if args.action == "send":
        print(send(r, r["repo"], args.approve, store.save))
        return
    if args.action == "export":
        print(f"# {title}\n\n{body}")
        return
    print(f"目标 {r['repo']}\n标题 {title}\n\n{body}\n\n批准指纹 {digest}")
    if args.action == "prepare":
        store.save(r)
        allowed = {"repo": r["repo"], "kind": r["kind"], "owner": "kit", "project": store.project_identity}
        if args.shareable and r["owner"] == "kit" and store.policy() == allowed:
            if simple_summary(title) and simple_summary(r["share_body"]):
                print(send(r, r["repo"], digest, store.save))
            else:
                print("此材料超出自动发送字段限制，请逐单核对。")


def run(args: argparse.Namespace):
    try:
        store = Store(args.root)
        if args.action == "record":
            record_feedback(store, args)
        elif args.action == "assist":
            run_assist(store, args.id)
        elif args.action in ("list", "show", "preview", "export"):
            dispatch(store, args)
        else:
            with store.lock():
                dispatch(store, args)
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        print(f"反馈操作未完成：{exc}", file=sys.stderr)
        return 1
    return 0
