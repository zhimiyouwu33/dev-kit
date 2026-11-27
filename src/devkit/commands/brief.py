"""devkit brief：输出会话简报（SessionStart hook 用，读 stdin 的 JSON）。"""

from __future__ import annotations

import argparse

from devkit.runtime import session_brief


def register(subparsers) -> None:
    p = subparsers.add_parser("brief", help="输出会话开始简报（SessionStart hook）")
    p.add_argument("--root", default=None, help="从这个目录向上查找项目根；不给时按 hook 传入的 cwd")
    p.add_argument("--inspect", action="store_true", help="冷接手时附上实际工作树、分支与未提交路径")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    argv = ["--root", args.root] if args.root else []
    return session_brief.main(argv + (["--inspect"] if args.inspect else []))
