#!/usr/bin/env python3
"""按拆分树为节点创建分支和 worktree，并打印节点 Agent 的启动提示。"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

try:
    from . import (
        contracts_check,
        design_gate,
        dispatch_context,
        ownership,
        role_policy,
        ticket_gate,
        ticket_lanes,
        treelib,
    )
    from .git_assist_lib import ref_exists, worktrees
    from .region_lock import region_lock
    from .spawn_contracts import git, related_contracts
    from .spawn_prompt import build_prompt, host_launch
except ImportError:
    import contracts_check
    import design_gate
    import dispatch_context
    import ownership
    import role_policy
    import ticket_gate
    import ticket_lanes
    import treelib
    from git_assist_lib import ref_exists, worktrees
    from region_lock import region_lock
    from spawn_contracts import git, related_contracts
    from spawn_prompt import build_prompt, host_launch


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("node", nargs="?")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]), help="项目根目录，默认按脚本位置推断")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--base", default="main")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ticket")
    ap.add_argument("--host", choices=("claude", "codex"))
    ap.add_argument("--unavailable", action="append", default=[])
    ap.add_argument("--reuse", action="store_true")
    ap.add_argument("--force", action="store_true")
    controls = ap.add_mutually_exclusive_group()
    controls.add_argument("--check-writer", action="store_true")
    controls.add_argument("--stop-writer", action="store_true")
    controls.add_argument("--transfer", metavar="NEW_SESSION")
    ap.add_argument("--side", action="store_true")
    ap.add_argument("--writer")
    ap.add_argument("--receiver")
    ap.add_argument("--decision", default="")
    a = ap.parse_args(argv)
    top = Path(git("rev-parse", "--show-toplevel", cwd=Path(a.root).resolve()).stdout.strip())
    try:
        if a.list or a.dry_run:
            return dispatch(a, top)
        with region_lock(top):
            if a.check_writer or a.stop_writer or a.transfer:
                action = "check" if a.check_writer else ("transfer" if a.transfer else "stop")
                ticket_lanes.change_writer(top, action, a.transfer, a.decision, a.receiver)
                return 0
            return dispatch(a, top)
    except (ValueError, KeyError, TypeError, OSError, subprocess.CalledProcessError) as exc:
        print(f"派发受阻：{exc}", file=sys.stderr)
        return 1


def dispatch(a, top):
    if a.list:
        nodes, status = treelib.parse_tree(top / "docs/architecture/tree.md")
        print(f"拆分树状态：{status or '未知'}")
        for n in nodes:
            print(f"  {n.id:<24} {n.type:<4} {n.desc}")
        return 0
    if not a.node:
        raise ValueError("需要节点路径，或使用 --list")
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
    if a.side:
        if not a.ticket or a.reuse or a.writer or a.receiver:
            raise ValueError("双票使用固定工单中的写者与接回人，需 --ticket 并使用独立工作树")
        if ref_exists("refs/heads/" + feat, top):
            raise ValueError("区域仍有普通施工分支，先完成接回")
        feat = ticket_lanes.branch(node, a.ticket)
        wt = wt / a.ticket
    elif ticket_lanes.branches(top, node):
        raise ValueError("同区仍有双票支线，先由接回人核对并接回")
    if bool(a.writer) != bool(a.receiver) or (a.writer and not a.ticket):
        raise ValueError("具名派发需要票据、写者及接回人")
    existing = ref_exists(f"refs/heads/{integ}", top)
    source = integ if existing else a.base
    previous_dispatch = ""
    same_legacy_ticket = False
    unconfirmed_reuse = False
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
        try:
            previous_dispatch = dispatch_context.current(wt)
            if previous_dispatch:
                _, old = ticket_lanes.read_pointer(wt)
                same_legacy_ticket = not old.get("writer") and old["ticket"] == a.ticket and not a.writer
                unconfirmed_reuse = not old.get("writer") and not same_legacy_ticket and not a.dry_run
                if old.get("writer") and old["ticket"] == a.ticket:
                    raise ValueError("同票接替使用 --transfer，不能重派以改变身份")
                if old.get("writer") and (not old.get("stopped") or ticket_lanes.actor() != old["receiver"]):
                    raise ValueError("原写者须显式停工，并由接回人复核")
        except (ValueError, OSError) as exc:
            print(f"无法核对工作树派发引用：{exc}", file=sys.stderr)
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
        print(f"错误：{prefix}spec/SPEC.md：{exc}", file=sys.stderr)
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
        host = a.host or role_policy.current_host()
        if host is None and a.unavailable:
            raise ValueError("未识别当前宿主，请指定 --host")
        if host is None:
            # Shell callers historically received the Codex launch example; no host is started.
            launch = host_launch(config.stdout, "codex", codex_root)
        else:
            launch = host_launch(config.stdout, host, wt if host == "claude" else codex_root, a.unavailable)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"错误：{revision} 的 toolkit/agents.toml 配置无效：{exc}", file=sys.stderr)
        return 1
    assignment = None
    authority = {}
    container_identity = None
    if a.writer:
        authority = dict(writer=ticket_gate.ident(a.writer), receiver=ticket_gate.ident(a.receiver), generation=1)
        if ticket_lanes.actor() != a.receiver:
            raise ValueError("由登记接回人执行具名派发")
    if not a.dry_run or a.ticket or a.reuse:
        try:
            plan_info = design_gate.require_ready(top, revision)
            assignment = ticket_gate.start(top, revision, plan_info, node, a.ticket)
            if unconfirmed_reuse:
                raise ValueError("旧票换派需要原写者显式停工，并由接回人确认")
            if assignment and assignment.get("lane") and not a.side:
                raise ValueError("固定工单声明了有界双票，请使用 --side 或先改为批准的串行工单")
            if a.side:
                lane = ticket_lanes.pair(top, revision, plan_info, assignment)
                if ticket_lanes.actor() != lane["receiver"]:
                    raise ValueError("双票须由已登记接回人派发")
                if (wt.parent.exists() or wt.parent.is_symlink()) and dispatch_context.directory_identity(
                    wt.parent
                ) is None:
                    raise ValueError("双票工作树容器或其上级路径含符号链接，无法确认目录身份")
                peer_branch = ticket_lanes.branch(node, lane["peer"])
                for existing_branch in ticket_lanes.branches(top, node):
                    if existing_branch != peer_branch or existing_branch not in worktrees(top):
                        raise ValueError("同区有其他支线，无法核对写权")
                    _, peer_record = ticket_lanes.lease(worktrees(top)[peer_branch], revision, node, lane["peer"])
                    candidate_identity = peer_record.get("container_identity")
                    if dispatch_context.matches_directory_identity(wt.parent, candidate_identity):
                        container_identity = candidate_identity
                allowed = lane["paths"]
                authority = dict(side=True, writer=lane["writer"], receiver=lane["receiver"], generation=1)
                if container_identity:
                    authority["container_identity"] = container_identity
            if any(n.id.startswith(node + "/") for n in nodes):
                raise ValueError("仅可派发写域互斥的叶节点")
            if plan_info["route"] == "new" and tag.returncode:
                raise ValueError("必须在已批准设计上运行 devkit design verify，验证新项目骨架")
        except (ValueError, OSError, KeyError) as exc:
            print(f"设计门禁：{exc}", file=sys.stderr)
            return 1

    plan = [] if existing else [("git", "branch", integ, revision)]
    plan.append(("git", "worktree", "add", "-b", feat, str(wt), revision))
    if a.reuse:
        plan = []
    print("复用已登记的区域工作树" if a.reuse else "将执行：")
    for p in plan:
        print("  " + " ".join(p))
    created_container_identity = None
    if not a.dry_run:
        if a.side and not wt.parent.exists() and not wt.parent.is_symlink():
            created_container_identity = dispatch_context.create_owned_directory(wt.parent)
            if created_container_identity is None:
                raise ValueError("无法安全创建双票工作树容器")
            if created_container_identity:
                authority["container_identity"] = created_container_identity
        else:
            wt.parent.mkdir(parents=True, exist_ok=True)
        for p in plan:
            r = subprocess.run(list(p), cwd=top, text=True, capture_output=True)
            if r.returncode != 0:
                if created_container_identity:
                    dispatch_context.remove_owned_empty_directory(wt.parent, created_container_identity)
                print(f"失败：{' '.join(p)}\n{r.stderr}", file=sys.stderr)
                return 1

    prompt = build_prompt(wt, byid[node], feat, revision, provided, consumed, parents, tests, allowed)
    if assignment:
        prompt = dispatch_context.describe(revision, assignment, allowed, tests) + "\n" + prompt
        if not a.dry_run:
            try:
                dispatch_context.check_checkout(wt, assignment)
                if same_legacy_ticket:
                    ticket_lanes.lease(wt, revision, node, a.ticket)
                else:
                    dispatch_context.remember(wt, revision, node, a.ticket, previous_dispatch, **authority)
            except (ValueError, OSError) as exc:
                print(f"派发未完成，请核对工作树后用 --reuse 重试：{exc}", file=sys.stderr)
                return 1
    if ref_exists(f"{revision}:docs/engineering.md", top):
        prompt += f"""
10. 工程规范：git show {revision}:docs/engineering.md。SPEC、契约和适用 ADR 也使用该基点。
用 git ls-tree -r --name-only {revision} -- toolkit/upstream/mattpocock/ 核对项目固定技能。
按本次任务点名独立技能；用 git show {revision}:<参考文件路径> 查原件。"""
    state = "派发预览" if a.dry_run else ("工作树已复用" if a.reuse else "工作树已创建")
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
