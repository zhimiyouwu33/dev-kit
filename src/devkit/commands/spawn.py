"""devkit spawn：为节点创建分支与 worktree，并打印启动提示。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core.project import find_root
from devkit.runtime import spawn


def register(subparsers) -> None:
    p = subparsers.add_parser("spawn", help="派发节点：建分支和 worktree，打印启动提示")
    p.add_argument("node", nargs="?", help="节点路径，如 domains/billing")
    p.add_argument("--root", type=Path, default=None, help="项目根目录，默认自动查找")
    p.add_argument("--list", action="store_true", help="列出节点")
    p.add_argument("--base", default="main", help="基准分支")
    p.add_argument("--dry-run", action="store_true", help="只打印计划")
    p.add_argument("--ticket", help="现有 tasks.md 的唯一票号")
    p.add_argument("--host", choices=("claude", "codex"), help="当前施工宿主（会话内自动识别）")
    p.add_argument("--unavailable", action="append", default=[], help="本次已失败的模型，仅选预授权同档替代")
    p.add_argument("--reuse", action="store_true", help="在现有干净工作树开始一张新票")
    p.add_argument("--force", action="store_true", help="跳过「拆分树已确认」检查")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    argv = ["--root", str(args.root or find_root()), "--base", args.base]
    for flag in ("list", "dry_run", "force", "reuse"):
        if getattr(args, flag):
            argv.append("--" + flag.replace("_", "-"))
    if args.host:
        argv.extend(["--host", args.host])
    for model in args.unavailable:
        argv.extend(["--unavailable", model])
    if args.ticket:
        argv.extend(["--ticket", args.ticket])
    if args.node:
        argv.append(args.node)
    return spawn.main(argv)
