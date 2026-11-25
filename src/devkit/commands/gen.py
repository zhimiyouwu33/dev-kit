"""devkit gen：生成适配文件；--install-user 把 Codex 用户级配置装到 <home>/.codex/。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit.core.codex_user import install_user
from devkit.core.project import find_root
from devkit.runtime import gen_adapters


def register(subparsers) -> None:
    p = subparsers.add_parser("gen", help="生成 Claude Code 与 Codex 的适配文件")
    p.add_argument("--root", type=Path, default=None, help="项目根目录（默认自动查找）")
    p.add_argument("--check", action="store_true", help="只检查生成物是否是最新的")
    p.add_argument("--install-user", action="store_true", help="把 Codex 用户级 hooks 与子 Agent 装到 <home>/.codex/")
    p.add_argument("--home", type=Path, default=None, help="用户主目录（默认 ~）")
    p.add_argument("--yes", action="store_true", help="确认写入；没有它 --install-user 只打印计划")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = (args.root or find_root()).resolve()
    if args.install_user:
        home = (args.home or Path.home()).expanduser()
        for line in install_user(root, home, apply=args.yes):
            print(line)
        if not args.yes:
            print("以上是计划；加 --yes 才会写入。", file=sys.stderr)
            return 1
        return 0
    argv = ["--root", str(root)] + (["--check"] if args.check else [])
    return gen_adapters.main(argv)
