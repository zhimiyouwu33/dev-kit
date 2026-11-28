"""Create a verified, project-specific entry outside the workspace."""

import sys
from pathlib import Path

from devkit.core.project_program import create_launcher


def register(subparsers):
    p = subparsers.add_parser("launcher", help="从专用 wheel 安装创建项目启动脚本")
    p.add_argument("--root", type=Path, required=True, help="项目工作区")
    p.add_argument("--output", type=Path, required=True, help="自有目录中尚不存在的脚本路径")
    p.add_argument("--sha256", required=True, help="已核验的安装 wheel SHA-256")
    p.set_defaults(func=run)


def run(args):
    try:
        print(create_launcher(args.root, args.output, args.sha256))
    except (OSError, ValueError, KeyError) as exc:
        print(f"创建项目入口受阻：{exc}", file=sys.stderr)
        return 1
    return 0
