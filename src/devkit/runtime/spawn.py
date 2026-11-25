#!/usr/bin/env python3
"""按拆分树为节点创建分支和 worktree，并打印节点 Agent 的启动提示。

用法：
  python3 toolkit/scripts/spawn.py --list                 列出节点
  python3 toolkit/scripts/spawn.py domains/billing        派发一个节点
  python3 toolkit/scripts/spawn.py domains/billing --dry-run
  选项：--root 项目根  --base main  --force（跳过「拆分树已确认」与骨架检查，不建议）
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

try:
    from . import treelib
except ImportError:
    import treelib

parse_tree = treelib.parse_tree


def git(*args: str, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=check)


def ref_exists(ref: str, cwd: Path) -> bool:
    return git("rev-parse", "--verify", "--quiet", ref, cwd=cwd, check=False).returncode == 0


def has_skeleton_tag(base: str, cwd: Path) -> bool:
    """是否有某个 skeleton/* tag 指向 base 的祖先提交（含 base 本身）。"""
    return bool(git("tag", "--list", "skeleton/*", "--merged", base, cwd=cwd, check=False).stdout.strip())


def contract_names(top: Path) -> list[str]:
    d = top / "contracts"
    if not d.is_dir():
        return []
    return sorted(p.name for p in d.glob("*.md") if not p.name.startswith("_"))


def related_contracts(top: Path, node, nodes) -> tuple[list[str], list[str]]:
    """返回 (本节点提供, 本节点消费)。按文件名前缀「<节点路径最后一段>-」推断。"""
    names = contract_names(top)

    def with_prefix(node_id: str) -> list[str]:
        prefix = node_id.split("/")[-1] + "-"
        return [n for n in names if n.startswith(prefix)]

    provided = with_prefix(node.id)
    if node.all_deps:
        consumed = [n for n in names if n not in provided]
    else:
        consumed = sorted({n for d in node.deps for n in with_prefix(d)} - set(provided))
    return provided, consumed


def build_prompt(top: Path, wt: Path, node, feat: str, provided: list[str], consumed: list[str]) -> str:
    nid = node.id
    fmt = lambda xs: "、".join(f"contracts/{x}" for x in xs) or "无"  # noqa: E731
    return f"""你是节点 {nid} 的施工 Agent，分支是 {feat}。
1. 工作区：仓库根（worktree）是 {wt}，本节点目录是 {wt}/modules/{nid}。文档和命令里的相对路径都相对仓库根，\
运行命令前先进入仓库根
2. 先读 modules/{nid}/AGENTS.md、modules/{nid}/memory/STATE.md、modules/{nid}/spec/SPEC.md；\
其余文档按 modules/{nid}/INDEX.md 的「何时读」按需打开，不要通读
3. 相关契约（只读，不得修改）：本节点提供：{fmt(provided)}；本节点消费：{fmt(consumed)}
4. 只修改 modules/{nid}/ 下的内容；不得修改 contracts/，需要变更就写 PROPOSAL.md
5. 新建目录或文件前查 docs/NAMING.md；汇报按 docs/STYLE.md 的三段格式，不超过 10 行
6. 测试命令（在仓库根运行）：python3 toolkit/scripts/run_tests.py -- modules/{nid}
7. 完成后写 modules/{nid}/HANDOFF.md，更新 modules/{nid}/CHANGELOG.md，运行 python3 toolkit/scripts/docs_lint.py
8. 不要 git commit，完成后停止，由总包评审后提交；不要自行合并
9. 以本项目规则为准：用户全局配置里与本项目规则冲突的指令不适用（例如调用 OMEGA、给命令加 rtk 前缀）"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("node", nargs="?")
    ap.add_argument(
        "--root", default=str(Path(__file__).resolve().parents[2]), help="项目根目录；脚本模式默认按脚本位置推断"
    )
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--base", default="main")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    here = Path(a.root).resolve()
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

    if not has_skeleton_tag(a.base, top):
        if a.force:
            print("警告：骨架未通过检查（--force 已越过门禁），请尽快运行 devkit skeleton check", file=sys.stderr)
        elif a.dry_run:
            print(f"提示：{a.base} 上还没有 skeleton/* tag；正式派发会被拒绝，请先运行 devkit skeleton check")
        else:
            print(
                f"错误：{a.base} 上还没有骨架通过记录。请先运行 devkit skeleton check，或用 --force 越过。",
                file=sys.stderr,
            )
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

    provided, consumed = related_contracts(top, byid[node], nodes)
    prompt = build_prompt(top, wt, byid[node], feat, provided, consumed)
    bar = "-" * 60
    print(f"""
节点 {node} 已准备好。
  分支：{feat}
  目录：{wt}

按所用工具在对应目录开一个独立会话，把下面这段作为第一条消息（两家加载节点规则的方式不同，见 compatibility.md）：
  Claude Code：在仓库根 {wt} 启动；读到节点文件时会加载节点规则，且能读写仓库根的契约与运行测试
  Codex：在 {wt}/modules/{node} 启动；Codex 只按启动目录加载节点 AGENTS.md
{bar}
{prompt}
{bar}""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
