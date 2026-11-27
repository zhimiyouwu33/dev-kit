#!/usr/bin/env python3
"""git 助手：提交、合并、同步、打 tag、推送计划、清理（ADR 0018）。每个动作的输出不超过 5 行。

用法：
  python3 toolkit/scripts/git_assist.py checkpoint <节点> -m <信息>
  python3 toolkit/scripts/git_assist.py integrate <节点> [--to-main]
  python3 toolkit/scripts/git_assist.py sync [<节点>]
  python3 toolkit/scripts/git_assist.py tag <名字> [-m 说明]
  python3 toolkit/scripts/git_assist.py push-plan [--remote origin]
  python3 toolkit/scripts/git_assist.py push [--remote origin] [--yes]
  python3 toolkit/scripts/git_assist.py tidy
选项：--root 项目根（写在动作之前）。只用标准库。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    from . import git_assist_lib as lib
    from . import git_assist_merge as merge
    from . import git_assist_ops as ops
    from . import git_assist_remote as remote
    from .region_lock import region_lock
except ImportError:
    import git_assist_lib as lib
    import git_assist_merge as merge
    import git_assist_ops as ops
    import git_assist_remote as remote
    from region_lock import region_lock


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]), help="项目根目录")
    sub = ap.add_subparsers(dest="action", required=True)
    p = sub.add_parser("checkpoint", help="提交节点目录内的改动")
    p.add_argument("node")
    p.add_argument("-m", "--message", required=True)
    p = sub.add_parser("integrate", help="节点分支并入区域集成分支")
    p.add_argument("node")
    p.add_argument("--to-main", action="store_true", help="再把集成分支并入 main")
    p = sub.add_parser("sync", help="把 main 合并进节点分支")
    p.add_argument("node", nargs="?")
    p = sub.add_parser("tag", help="打附注 tag")
    p.add_argument("name")
    p.add_argument("-m", "--message")
    for name in ("push-plan", "push"):
        p = sub.add_parser(name)
        p.add_argument("--remote", default="origin")
        if name == "push":
            p.add_argument("--yes", action="store_true", help="用户已批准，才真正推送")
    sub.add_parser("tidy", help="清理已合并的节点分支与 worktree")
    return ap


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    here = Path(a.root).resolve()
    r = lib.git("rev-parse", "--show-toplevel", cwd=here)
    if r.returncode != 0:
        return lib.fail(f"错误：{here} 不在 git 仓库内")
    top = Path(r.stdout.strip())
    if a.action in {"checkpoint", "integrate", "sync"}:
        try:
            with region_lock(top):
                if a.action == "checkpoint":
                    return ops.checkpoint(top, a.node, a.message)
                if a.action == "integrate":
                    return merge.integrate(top, a.node, a.to_main)
                return merge.sync(top, a.node)
        except (ValueError, OSError) as exc:
            return lib.fail(f"区域操作受阻：{exc}")
    if a.action == "tag":
        return ops.tag(top, a.name, a.message)
    if a.action == "push-plan":
        return remote.push_plan(top, a.remote)
    if a.action == "push":
        return remote.push(top, a.remote, a.yes)
    return remote.tidy(top)


if __name__ == "__main__":
    sys.exit(main())
