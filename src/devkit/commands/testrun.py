"""devkit test：运行测试并只输出摘要。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core.project import find_root
from devkit.runtime import run_tests


def register(subparsers) -> None:
    p = subparsers.add_parser("test", help="运行测试，只输出摘要")
    p.add_argument("--root", type=Path, default=None, help="项目根目录，默认自动查找")
    p.add_argument("--cmd", help="测试命令；不给则用 pytest")
    p.add_argument("--junit", help="测试命令自己写出的 JUnit XML 路径（配合 --cmd）")
    p.add_argument("rest", nargs=argparse.REMAINDER, help="`--` 之后的参数原样传给测试命令")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    argv = ["--root", str(args.root or find_root())]
    if args.cmd:
        argv += ["--cmd", args.cmd]
    if args.junit:
        argv += ["--junit", args.junit]
    return run_tests.main(argv + list(args.rest))
