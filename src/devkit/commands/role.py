"""Read the effective capability and model without starting an agent."""

import argparse
import subprocess
import sys
from pathlib import Path

from devkit.core.project import find_root
from devkit.runtime import role_policy


def register(subparsers):
    p = subparsers.add_parser("role", help="查询固定基点上当前宿主的角色、模型替代和预算")
    p.add_argument("name", help="node 或 agents.toml 登记的子角色名")
    p.add_argument("--host", choices=["codex", "claude"], help="默认识别当前宿主")
    p.add_argument("--root", type=Path)
    p.add_argument("--base", default="HEAD", help="派发基点")
    p.add_argument("--unavailable", action="append", default=[], help="本次已失败的模型，可重复")
    p.set_defaults(func=run)


def run(args: argparse.Namespace):
    root = args.root or find_root()
    try:
        rev = subprocess.check_output(
            ["git", "rev-parse", "--verify", "--end-of-options", args.base + "^{commit}"], cwd=root, text=True
        ).strip()
        config = subprocess.check_output(["git", "show", f"{rev}:toolkit/agents.toml"], cwd=root, text=True)
        host = args.host or role_policy.current_host()
        tier, model, effort = role_policy.select(config, host, args.name, args.unavailable)
    except (TypeError, KeyError, AttributeError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"无法选定角色：{exc}", file=sys.stderr)
        return 1
    print(f"{rev} {host} {args.name} {tier} 模型 {model or '宿主默认'}，思考深度 {effort or '宿主默认'}")
    return 0
