#!/usr/bin/env python3
"""按拆分树为节点创建分支和 worktree，并打印节点 Agent 的启动提示。"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

try:
    from . import contracts_check, design_gate, ownership, ticket_gate, treelib
    from .git_assist_lib import ref_exists, worktrees
    from .spawn_prompt import build_prompt, codex_launch
except ImportError:
    import contracts_check
    import design_gate
    import ownership
    import ticket_gate
    import treelib
    from git_assist_lib import ref_exists, worktrees
    from spawn_prompt import build_prompt, codex_launch


def git(*args: str, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=check)


def related_contracts(top: Path, revision: str, node, nodes, spec: str) -> tuple[list[str], list[str]]:
    paths = git("ls-tree", "--name-only", revision + ":contracts", cwd=top, check=False).stdout.splitlines()
    names = sorted(p for p in paths if p.endswith(".md") and not p.startswith("_"))
    # 显式提供方优先，旧契约仅在末段名称唯一时按前缀推断。
    by_provider: dict[str, set[str]] = {}
    for name in names:
        body = git("show", f"{revision}:contracts/{name}", cwd=top).stdout
        owner = re.search(r"^- 提供方[：:][ \t]*`?([\w/-]+)", body, re.M)
        if owner:
            by_provider.setdefault(owner[1], set()).add(name)
        else:
            matches = [n.id for n in nodes if name.startswith(n.id.split("/")[-1] + "-")]
            if len(matches) == 1:
                by_provider.setdefault(matches[0], set()).add(name)
    provided = by_provider.get(node.id, set())
    explicit = {f"{name}.md" for name, _, _ in contracts_check.parse_deps(spec)}
    if node.all_deps:
        consumed = set(names) - provided
    elif explicit:
        consumed = explicit
    else:
        consumed = {name for dep in node.deps for name in by_provider.get(dep, ())} - provided
    return sorted(provided), sorted(consumed)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("node", nargs="?")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]), help="项目根目录，默认按脚本位置推断")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--base", default="main")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ticket")
    ap.add_argument("--reuse", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)
    top = Path(git("rev-parse", "--show-toplevel", cwd=Path(a.root).resolve()).stdout.strip())
    if a.list:
        nodes, status = treelib.parse_tree(top / "docs/architecture/tree.md")
        print(f"拆分树状态：{status or '未知'}")
        for n in nodes:
            print(f"  {n.id:<24} {n.type:<4} {n.desc}")
        return 0
    if not a.node:
        ap.error("需要节点路径，或使用 --list")
    node = a.node.strip("/")
    if git("status", "--porcelain", cwd=top).stdout.strip() and not a.dry_run:
        print("错误：工作区有未提交的改动，请先提交，再派发。", file=sys.stderr)
        return 1
    if not ref_exists(a.base, top):
        print(f"错误：基准分支 {a.base} 不存在。", file=sys.stderr)
        return 1

    integ = ownership.region(top, node, a.base)
    feat = "feat/" + node.replace("/", "-")
    wt = top.parent / f"{top.name}-wt" / node.replace("/", "-")
    existing = ref_exists(f"refs/heads/{integ}", top)
    source = integ if existing else a.base
    if a.reuse:
        if (
            not a.ticket
            or not wt.is_dir()
            or worktrees(top).get(feat) != wt
            or git("symbolic-ref", "--short", "HEAD", cwd=wt, check=False).stdout.strip() != feat
        ):
            print("复用需要已派发的正确区域工作树和 --ticket", file=sys.stderr)
            return 1
        common = ("rev-parse", "--path-format=absolute", "--git-common-dir")
        if git(*common, cwd=wt).stdout != git(*common, cwd=top).stdout:
            print("区域工作树并非本仓登记的工作树", file=sys.stderr)
            return 1
        if git("status", "--porcelain", cwd=wt).stdout.strip():
            print("在途工作未保存，不可开始新票", file=sys.stderr)
            return 1
        source = feat
    resolved = git("rev-parse", "--verify", f"{source}^{{commit}}", cwd=top, check=False)
    if resolved.returncode != 0:
        print(f"错误：{source} 不是可检出的提交。", file=sys.stderr)
        return 1
    revision = resolved.stdout.strip()
    if a.reuse and git("rev-parse", "HEAD", cwd=wt).stdout.strip() != revision:
        print("区域工作树提交与实际派发不一致", file=sys.stderr)
        return 1
    ancestor = git("merge-base", "--is-ancestor", a.base, revision, cwd=top, check=False)
    if ancestor.returncode or (
        existing
        and not ref_exists(f"refs/heads/{a.base}", top)
        and git("rev-parse", f"{a.base}^{{commit}}", cwd=top).stdout.strip() != revision
    ):
        print(
            f"错误：{integ} 的实际提交 {revision} 与基线 {a.base} 不符。请先同步集成分支；"
            f"若要沿用该提交，指定 --base {revision}。",
            file=sys.stderr,
        )
        return 1
    tree = git("show", f"{revision}:docs/architecture/tree.md", cwd=top, check=False)
    nodes, status = treelib.parse_tree_text(tree.stdout)
    byid = {n.id: n for n in nodes}
    if node not in byid:
        print(f"错误：节点 {node} 不在 {source}@{revision} 的拆分树中，请核对节点或同步集成分支。", file=sys.stderr)
        return 1
    if status != "已确认" and not (a.force and a.dry_run):
        print(f"错误：{source} 的拆分树状态是「{status or '未知'}」，必须是「已确认」才能派发。", file=sys.stderr)
        return 1
    prefix = f"modules/{node}/"
    entries = [prefix + doc for doc in ("AGENTS.md", "memory/STATE.md", "spec/SPEC.md", "INDEX.md")]
    parents = [str(p) for p in reversed(Path(node).parents) if str(p) in byid]
    entries.extend(f"modules/{p}/spec/SPEC.md" for p in parents)
    known = git("ls-tree", "-r", "--name-only", revision, "--", *entries, cwd=top).stdout.splitlines()
    missing = sorted(set(entries) - set(known))
    if missing:
        print(f"错误：{source}@{revision} 缺少节点入口 {', '.join(missing)}。请补齐或同步集成分支。", file=sys.stderr)
        return 1
    tag = git("describe", "--tags", "--abbrev=0", "--match", "skeleton/*", revision, cwd=top, check=False)
    try:
        allowed, tests = ownership.spawn_scope(top, a.base, revision, node, status)
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    if allowed is not None:
        print(f"存量基线检查通过：{revision}")
    elif tag.returncode == 0:
        tag_name = tag.stdout.strip()
        tag_sha = git("rev-parse", f"{tag_name}^{{commit}}", cwd=top).stdout.strip()
        print(f"骨架记录：{tag_name} @ {tag_sha}")
    elif a.dry_run:
        print(f"提示：{source} 上还没有 skeleton/* tag；正式派发会被拒绝，请先运行 devkit skeleton check")
    else:
        print(f"错误：{source} 上还没有骨架通过记录，请先运行 devkit skeleton check。", file=sys.stderr)
        return 1
    if not a.reuse and ref_exists(feat, top):
        print(f"错误：分支 {feat} 已存在，说明该节点已派发过。", file=sys.stderr)
        return 1
    if not a.reuse and wt.exists():
        print(f"错误：目录 {wt} 已存在。", file=sys.stderr)
        return 1

    spec = git("show", f"{revision}:{prefix}spec/SPEC.md", cwd=top).stdout
    try:
        provided, consumed = related_contracts(top, revision, byid[node], nodes, spec)
        for name, major, minor in contracts_check.parse_deps(spec):
            path = f"{revision}:contracts/{name}.md"
            obj = git("show", path, cwd=top, check=False)
            if not obj.returncode:
                version, _ = contracts_check.parse_contract(obj.stdout)
                if not version or version[0] != major or version[1] < minor:
                    raise ValueError(f"K001 {name} 不满足 ^{major}.{minor}")
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    for contract in consumed:
        if not ref_exists(f"{revision}:contracts/{contract}", top):
            print(
                f"错误：{source}@{revision} 缺少声明的契约 contracts/{contract}，请核对 SPEC 或同步集成分支。",
                file=sys.stderr,
            )
            return 1
    config = git("show", f"{revision}:toolkit/agents.toml", cwd=top, check=False)
    codex_root = wt if allowed else wt / "modules" / node
    try:
        launch = codex_launch(config.stdout, codex_root)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"错误：{revision} 的 toolkit/agents.toml 配置无效：{exc}", file=sys.stderr)
        return 1
    if not a.dry_run or a.ticket or a.reuse:
        try:
            plan_info = design_gate.require_ready(top, revision)
            ticket_gate.start(top, revision, plan_info, node, a.ticket)
            if any(n.id.startswith(node + "/") for n in nodes):
                raise ValueError("仅可派发写域互斥的叶节点")
            if plan_info["route"] == "new" and tag.returncode:
                raise ValueError("必须在已批准设计上运行 devkit design verify，验证新项目骨架")
        except (ValueError, OSError, KeyError) as exc:
            print(f"设计门禁：{exc}", file=sys.stderr)
            return 1

    plan = [] if existing else [("git", "branch", integ, revision)]
    plan.append(("git", "worktree", "add", "-b", feat, str(wt), revision))
    print("将执行：")
    for p in plan:
        print("  " + " ".join(p))
    if a.reuse:
        plan = []
    if not a.dry_run:
        wt.parent.mkdir(parents=True, exist_ok=True)
        for p in plan:
            r = subprocess.run(list(p), cwd=top, text=True, capture_output=True)
            if r.returncode != 0:
                print(f"失败：{' '.join(p)}\n{r.stderr}", file=sys.stderr)
                return 1

    prompt = build_prompt(wt, byid[node], feat, revision, provided, consumed, parents, tests, allowed)
    if ref_exists(f"{revision}:docs/engineering.md", top):
        prompt += f"""
10. 工程规范：git show {revision}:docs/engineering.md。SPEC、契约和适用 ADR 也使用该基点。
用 git ls-tree -r --name-only {revision} -- toolkit/upstream/mattpocock/ 核对项目固定技能。
按本次任务点名独立技能；用 git show {revision}:<参考文件路径> 查原件。"""
    state = "派发预览" if a.dry_run else "工作树已创建"
    bar = "-" * 60
    print(f"""
节点 {node}：{state}。
  派发基线：{source} @ {revision}
  分支：{feat}
  目录：{wt}

按所用工具在对应目录开一个独立会话，把下面这段作为第一条消息（两家加载节点规则的方式不同，见 compatibility.md）：
  Claude Code：在仓库根 {wt} 启动；读到节点文件时会加载节点规则，且能读写仓库根的契约与运行测试
  Codex：在 {codex_root} 启动；按提示读取节点 AGENTS.md
  {launch}
{bar}
{prompt}
{bar}""")
    return 0


if __name__ == "__main__":
    sys.exit(main())
