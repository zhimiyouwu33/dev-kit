"""devkit skill：列出、新增、启停、删除项目技能，并重新生成适配文件。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from devkit.core import skills
from devkit.core.project import find_root
from devkit.core.templates import BASE_ROOT
from devkit.core.upgrade_plan import check_writer_version


def register(subparsers) -> None:
    p = subparsers.add_parser("skill", help="管理技能：list / new / enable / disable / remove；项目外可读取内置方法")
    p.add_argument("--root", type=Path, default=None, help="项目根目录（默认自动查找）")
    sub = p.add_subparsers(dest="action", metavar="<动作>", required=True)
    actions = [sub.add_parser("list", help="列出技能与子 Agent")]
    read = sub.add_parser("read-builtin", help="只读输出可在项目外使用的内置技能正文")
    read.add_argument("name", choices=("requirements-triage", "requirements-tree"), help="可独立使用的内置技能")
    native = sub.add_parser("codex-config", help="为本次 Codex 会话选择项目内的固定技能")
    native.add_argument("names", nargs="*", metavar="技能名")
    native.add_argument(
        "--exclude-path",
        action="append",
        default=[],
        metavar="SKILL.md",
        help="仅本会话屏蔽宿主已发现的冲突路径，可重复",
    )
    actions.append(native)
    n = sub.add_parser("new", help="新增项目技能")
    n.add_argument("name", help="小写字母、数字、短横线")
    n.add_argument("--manual", action="store_true", help="只许手动调用")
    n.add_argument("--tier", choices=skills.TIERS, default="standard", help="档位，默认 standard")
    n.add_argument("--description", default=None, help="技能说明")
    actions.append(n)
    for action, text in (("enable", "启用技能"), ("disable", "停用技能"), ("remove", "删除项目技能")):
        a = sub.add_parser(action, help=text)
        a.add_argument("name")
        actions.append(a)
    # 与其他命令一致：--root 写在动作前后都可以；SUPPRESS 让动作层没写时不覆盖上一层的值
    for a in actions:
        a.add_argument("--root", type=Path, default=argparse.SUPPRESS, help="项目根目录（默认自动查找）")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    try:
        if args.action == "read-builtin":
            source = BASE_ROOT / "toolkit" / "skills" / args.name / "SKILL.md"
            print(source.read_text(encoding="utf-8"), end="")
            return 0
        root = (args.root or find_root()).resolve()
        if args.action == "codex-config":
            from devkit.core.codex_skills import config_for

            print(config_for(root, args.names, args.exclude_path))
            return 0
        if args.action == "list":
            print(skills.list_text(root))
            return 0
        check_writer_version(root)
        if args.action == "new":
            msgs = skills.new_skill(root, args.name, args.manual, args.tier, args.description)
        elif args.action == "remove":
            msgs = skills.remove_skill(root, skills.resolve(root, args.name))
        else:
            return skills.regenerate_toggle(root, skills.resolve(root, args.name), args.action == "enable")
    except (skills.SkillError, ValueError, OSError, KeyError, IndexError, TimeoutError) as e:
        print(f"E {e}", file=sys.stderr)
        return 1
    for m in msgs:
        print(m)
    return skills.regenerate(root)
