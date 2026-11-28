"""devkit gen：生成适配文件；--install-user 把 Codex 用户级配置装到 <home>/.codex/。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit.core import project_roles
from devkit.core.codex_user import install_user
from devkit.core.project import find_root
from devkit.core.upgrade_plan import check_writer_version
from devkit.runtime import gen_adapters


def register(subparsers) -> None:
    p = subparsers.add_parser("gen", help="生成 Claude Code 与 Codex 的适配文件")
    p.add_argument("--root", type=Path, default=None, help="项目根目录（默认自动查找）")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--project-roles", action="store_true", help="预览可信项目的 Codex 角色；--yes 采用")
    mode.add_argument("--check", action="store_true", help="只检查生成物是否是最新的")
    mode.add_argument(
        "--install-user", action="store_true", help="把 Codex 用户级 hooks 与子 Agent 装到 <home>/.codex/"
    )
    p.add_argument("--home", type=Path, default=None, help="用户主目录（默认 ~）")
    p.add_argument("--yes", action="store_true", help="确认写入；没有它 --install-user 只打印计划")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = (args.root or find_root()).resolve()
    if (args.install_user and args.yes) or (not args.install_user and not args.check):
        try:
            check_writer_version(root)
        except (ValueError, OSError) as exc:
            print(f"错误：{exc}", file=sys.stderr)
            return 1
    if args.project_roles:
        try:
            for line in project_roles.adopt(root, args.home, args.yes):
                print(line)
            if not args.yes:
                print("以上是项目角色预览；采用时加 --yes。")
            return 0
        except (OSError, ValueError, KeyError, TypeError, TimeoutError) as exc:
            print(f"项目角色受阻：{exc}", file=sys.stderr)
            return 1
    if args.install_user:
        home = (args.home or Path.home()).expanduser()
        for line in install_user(
            root, home, apply=args.yes, codex_home=project_roles.host_env(args.home)["CODEX_HOME"]
        ):
            print(line)
        if not args.yes:
            print("以上是计划；加 --yes 才会写入。", file=sys.stderr)
            return 1
        return 0
    argv = ["--root", str(root)] + (["--check"] if args.check else [])
    return gen_adapters.main(argv)
