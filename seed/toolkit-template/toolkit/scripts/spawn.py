#!/usr/bin/env python3
"""按拆分树为节点创建分支和 worktree，并打印节点 Agent 的启动提示。

用法：
  python3 toolkit/scripts/spawn.py --list                 列出节点
  python3 toolkit/scripts/spawn.py domains/billing        派发一个节点
  python3 toolkit/scripts/spawn.py domains/billing --dry-run
  选项：--base main  --force（跳过「拆分树已确认」检查，不建议）
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from treelib import parse_tree


def git(*args: str, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=check)


def ref_exists(ref: str, cwd: Path) -> bool:
    return git("rev-parse", "--verify", "--quiet", ref, cwd=cwd, check=False).returncode == 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("node", nargs="?")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--base", default="main")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    here = Path(__file__).resolve().parents[2]
    top = Path(git("rev-parse", "--show-toplevel", cwd=here).stdout.strip())
    nodes, status = parse_tree(top / "docs/architecture/tree.md")
    byid = {n.id: n for n in nodes}

    if a.list:
        print(f"拆分树状态：{status or '未知'}")
        for n in nodes:
            print(f"  {n.id:<24} {n.type:<4} {n.desc}")
        return 0
    if not a.node:
        ap.error("需要节点路径，或使用 --list")
    node = a.node.strip("/")
    if node not in byid:
        print(f"错误：节点 {node} 不在 docs/architecture/tree.md 中。可用：{', '.join(byid)}", file=sys.stderr)
        return 1
    if status != "已确认" and not a.force:
        print(f"错误：拆分树状态是「{status or '未知'}」，必须是「已确认」才能派发。", file=sys.stderr)
        return 1
    node_dir = top / "modules" / node
    if not node_dir.is_dir():
        print(f"错误：目录 modules/{node} 不存在，请先用 split 技能生成节点骨架。", file=sys.stderr)
        return 1
    if git("status", "--porcelain", cwd=top).stdout.strip() and not a.dry_run:
        print("错误：工作区有未提交的改动，请先提交，再派发。", file=sys.stderr)
        return 1
    if not ref_exists(a.base, top):
        print(f"错误：基准分支 {a.base} 不存在。", file=sys.stderr)
        return 1

    region = node.split("/")[0]
    integ = f"integ/{region}"
    feat = "feat/" + node.replace("/", "-")  # 用短横线连接：父子节点的分支名不能互为路径前缀
    wt = top.parent / f"{top.name}-wt" / node.replace("/", "-")

    if ref_exists(feat, top):
        print(f"错误：分支 {feat} 已存在，说明该节点已派发过。", file=sys.stderr)
        return 1
    if wt.exists():
        print(f"错误：目录 {wt} 已存在。", file=sys.stderr)
        return 1

    plan = []
    if not ref_exists(integ, top):
        plan.append(("git", "branch", integ, a.base))
    plan.append(("git", "worktree", "add", "-b", feat, str(wt), integ))
    print("将执行：")
    for p in plan:
        print("  " + " ".join(p))
    if not a.dry_run:
        wt.parent.mkdir(parents=True, exist_ok=True)
        for p in plan:
            r = subprocess.run(list(p), cwd=top, text=True, capture_output=True)
            if r.returncode != 0:
                print(f"失败：{' '.join(p)}\n{r.stderr}", file=sys.stderr)
                return 1

    print(f"""
节点 {node} 已准备好。
  分支：{feat}
  目录：{wt}

在该目录里开一个独立会话（claude 或 codex），把下面这段作为第一条消息：
------------------------------------------------------------
你是节点 {node} 的施工 Agent，工作目录是 {wt}，分支是 {feat}。
1. 先读 modules/{node}/AGENTS.md、memory/STATE.md、spec/SPEC.md；其余文档按 modules/{node}/INDEX.md 的「何时读」按需打开，不要通读
2. 只修改 modules/{node}/ 下的内容；不得修改 contracts/，需要变更就写 PROPOSAL.md
3. 新建目录或文件前查 docs/NAMING.md；汇报按 docs/STYLE.md 的三段格式，不超过 10 行
4. 完成后写 HANDOFF.md，更新 CHANGELOG.md，运行 python3 toolkit/scripts/docs_lint.py，然后停止，不要自行合并
------------------------------------------------------------""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
