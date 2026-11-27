#!/usr/bin/env python3
"""按派发基点检查节点工作树的变动路径与写域。"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tomllib
from pathlib import Path

if __name__ == "__main__":
    sys.dont_write_bytecode = True

try:
    from . import design_gate, dispatch_context, git_assist_lib, ownership, ticket_gate, ticket_lanes, treelib
except ImportError:
    import design_gate
    import dispatch_context
    import git_assist_lib
    import ownership
    import ticket_gate
    import ticket_lanes
    import treelib


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="待评审工作树的根目录")
    parser.add_argument("--base", required=True, help="派发时记录的完整提交 SHA")
    parser.add_argument("--node", required=True, help="派发节点 ID")
    args = parser.parse_args(argv)

    root = args.root.resolve()
    try:
        prefix = git_assist_lib.git("rev-parse", "--show-prefix", cwd=root)
        if prefix.returncode or prefix.stdout != "\n":
            raise ValueError("--root 必须是 Git 工作树的根目录")
        base = ownership.commit(root, args.base)
        if base != args.base.lower():
            raise ValueError("--base 必须是派发时记录的完整提交 SHA")
        head = ownership.commit(root, "HEAD")
        if not git_assist_lib.is_ancestor(base, head, root):
            raise ValueError(f"基点 {base} 不是当前 HEAD {head} 的祖先")
        tree = git_assist_lib.git("show", f"{base}:docs/architecture/tree.md", cwd=root)
        if tree.returncode:
            raise ValueError(f"基点 {base} 缺少可读取的拆分树 docs/architecture/tree.md")
        nodes, _ = treelib.parse_tree_text(tree.stdout)
        if args.node not in {node.id for node in nodes}:
            raise ValueError(f"节点 {args.node} 没有登记在基点 {base} 的拆分树")
        allowed = ownership.roots(ownership.load(root, base), args.node)
        branch = git_assist_lib.git("symbolic-ref", "--short", "HEAD", cwd=root).stdout.strip()
        if branch in ticket_lanes.branches(root, args.node):
            _, record = ticket_lanes.read_pointer(root)
            if record["base"] != base or record["node"] != args.node or not record.get("side"):
                raise ValueError("支线派发身份与评审基点不符")
            node, reason = dispatch_context.recover(root)
            if node != args.node:
                raise ValueError(reason)
            plan = tomllib.loads(design_gate.content(root, base, design_gate.LAYOUT))
            item = ticket_gate.start(root, base, plan, node, record["ticket"])
            allowed = ticket_lanes.bounds(item, allowed)["paths"]
        # 分别检查提交差异和工作树状态，保留各层互相抵消的变动。
        paths = set(ownership.diff_paths(root, base, head)) | set(git_assist_lib.changed_paths(root))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"无法核对写域：{exc}", file=sys.stderr)
        return 2

    print(f"节点 {args.node}，派发基点 {base}，审查 HEAD {head}")
    print("允许写域：" + "、".join(allowed))
    violations = 0
    for path in sorted(paths):
        within = any(ownership.under(path, prefix) for prefix in allowed)
        print(f"{'范围内' if within else '越界'} {path!r}")
        violations += not within
    print(f"变动路径 {len(paths)} 项，越界 {violations} 项")
    return int(violations > 0)


if __name__ == "__main__":
    sys.exit(main())
