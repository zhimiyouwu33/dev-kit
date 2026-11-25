"""devkit docs：从命令解析器生成命令参考，--check 检查是否过期。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit.core import docs
from devkit.core.project import find_root


def register(subparsers) -> None:
    p = subparsers.add_parser("docs", help="生成命令参考 docs/agents/devkit-commands.md")
    p.add_argument("--root", type=Path, default=None, help="项目根目录（默认自动查找）")
    p.add_argument("--check", action="store_true", help="只检查命令参考是否是最新的，过期返回 1")
    p.add_argument("--out", type=Path, default=None, help=f"输出路径（默认 {docs.DEFAULT_OUT}）")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = (args.root or find_root()).resolve()
    fresh, path = docs.sync(root, args.out, args.check)
    if args.check:
        if not fresh:
            print(f"E {path} 已过期；运行 devkit docs 重新生成", file=sys.stderr)
            return 1
        print(f"{path} 已是最新")
        return 0
    print(f"{'已是最新' if fresh else '已更新'}：{path}")
    return 0
