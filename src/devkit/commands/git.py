"""devkit git：git 助手（提交、合并、同步、tag、推送计划、清理），参数透传给运行时。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core.project import find_root
from devkit.runtime import git_assist


def register(subparsers) -> None:
    p = subparsers.add_parser("git", help="git 助手：checkpoint、integrate、sync、tag、push-plan、push、tidy")
    p.add_argument("--root", type=Path, default=None, help="项目根目录，默认自动查找")
    p.add_argument("action_args", nargs=argparse.REMAINDER, help="动作与参数，见 devkit git -h 之后的说明")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    return git_assist.main(["--root", str(args.root or find_root()), *args.action_args])
