"""配置按工作树选择固定程序的日常入口。"""

import sys
from pathlib import Path

from devkit.core import daily_entry, entry_registry


def register(subparsers):
    parser = subparsers.add_parser("entry", help=__doc__)
    parser.set_defaults(func=run)
    subs = parser.add_subparsers(dest="action", required=True)
    install = subs.add_parser("install", help="在自有目录创建账户日常入口")
    install.add_argument("--output", type=Path, required=True, help="尚不存在的 devkit 路径")
    install.add_argument("--shared", type=Path, required=True, help="项目之外使用的共享 devkit 路径")
    select = subs.add_parser("select", help="检查并预览工作树入口，明确确认后切换")
    select.add_argument("--entry", type=Path, help="已安装的日常入口，默认取 PATH 中的 devkit")
    select.add_argument("--root", type=Path, required=True)
    select.add_argument("--launcher", type=Path, required=True, help="已校验的目标固定 launcher")
    select.add_argument("--previous", type=Path, help="切换时明确指定当前绑定的 launcher")
    select.add_argument("--apply", action="store_true", help="获准后保存本工作树的日常入口")


def run(args):
    try:
        if args.action == "install":
            print(entry_registry.install(args.output, args.shared))
        else:
            entry_registry.select(args.root, args.launcher, args.previous, args.apply, args.entry)
    except daily_entry.ERRORS as exc:
        print(f"日常入口受阻：{exc}", file=sys.stderr)
        return 1
    return 0
