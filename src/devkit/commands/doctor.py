"""devkit doctor：检查本机与项目环境，给出可操作的修复命令。"""

from __future__ import annotations

import argparse
from pathlib import Path

from devkit.core.doctor import FAIL, OK, WARN, run_checks
from devkit.core.project import find_root


def register(subparsers) -> None:
    p = subparsers.add_parser("doctor", help="检查环境、hooks、适配文件与重名，并给出修复命令")
    p.add_argument("--root", type=Path, default=None, help="项目根目录（默认自动查找）")
    p.add_argument("--home", type=Path, default=None, help="用户主目录（默认 ~）")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = (args.root or find_root()).resolve()
    home = (args.home or Path.home()).expanduser()
    checks = run_checks(root, home, explicit_home=home if args.home else None)
    for c in checks:
        print(f"{c.status} {c.name}：{c.detail}")
        if c.status != OK:
            print(f"    修复：{c.fix}")
    n = {s: sum(c.status == s for c in checks) for s in (OK, WARN, FAIL)}
    print(f"共 {len(checks)} 项：通过 {n[OK]}，警告 {n[WARN]}，失败 {n[FAIL]}")
    return 1 if n[FAIL] else 0
