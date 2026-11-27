"""统一更新受 uv 管理的本机 Kit、当前项目和可安全快进的区域。"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from devkit.core.update import execute


def register(subparsers):
    p = subparsers.add_parser("update", help="预览或确认更新本机 Kit、项目及空闲区域")
    p.add_argument("--channel", choices=["stable", "experimental", "fixed"], help="首次选择或切换来源")
    p.add_argument("--experimental-ref", help="指定官方实验分支，例如 refs/heads/feat/wk-design-01")
    p.add_argument("--git-url", help="固定 Git 来源，默认官方仓；本地仓使用 file:///绝对路径")
    p.add_argument("--commit", help="固定 Git 完整提交号")
    p.add_argument("--wheel", type=Path, help="固定的本地 wheel")
    p.add_argument("--sha256", help="wheel 的预期 SHA-256")
    p.add_argument("--root", type=Path, help="从该目录定位项目，默认当前目录")
    p.add_argument("--old-cli", type=Path, help="在途任务继续使用的独立旧版 uv 工具入口")
    p.add_argument("--resume", type=Path, help="重试原日志中的固定目标")
    p.add_argument("--restore-template", type=Path, help="从日志还原上次未提交的模板变更")
    p.add_argument("--restore-cli", type=Path, help="按日志核验并重装旧 CLI")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--yes", action="store_true", help="确认本次计划、来源选择及安全写入")
    mode.add_argument("--apply", action="store_true", help="展示计划后询问一次确认")
    mode.add_argument("--dry-run", action="store_true", help="只读预览（默认）")
    p.set_defaults(func=run)


def run(args: argparse.Namespace):
    try:
        return execute(args)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        print(f"更新受阻：{exc}", file=sys.stderr)
        return 1
