"""Resolve the Git checkout for a dispatch and create it only after approval."""

import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

try:
    from . import dispatch_context, ownership, ticket_lanes
    from .git_assist_lib import ref_exists, worktrees
    from .spawn_contracts import git
except ImportError:
    import dispatch_context
    import ownership
    import ticket_lanes
    from git_assist_lib import ref_exists, worktrees
    from spawn_contracts import git


@dataclass(frozen=True)
class Workspace:
    path: Path
    branch: str
    integration: str
    integration_exists: bool
    source: str
    revision: str
    previous_dispatch: str
    same_legacy_ticket: bool
    unconfirmed_reuse: bool


def resolve_workspace(a, top, node):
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
            return None
        common = ("rev-parse", "--path-format=absolute", "--git-common-dir")
        if git(*common, cwd=wt).stdout != git(*common, cwd=top).stdout:
            print("区域工作树并非本仓登记的工作树", file=sys.stderr)
            return None
        if git("status", "--porcelain", cwd=wt).stdout.strip():
            print("在途工作未保存，不可开始新票", file=sys.stderr)
            return None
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
            return None
        source = feat
    resolved = git("rev-parse", "--verify", f"{source}^{{commit}}", cwd=top, check=False)
    if resolved.returncode != 0:
        print(f"错误：{source} 不是可检出的提交。", file=sys.stderr)
        return None
    revision = resolved.stdout.strip()
    if a.reuse and git("rev-parse", "HEAD", cwd=wt).stdout.strip() != revision:
        print("区域工作树提交与实际派发不一致", file=sys.stderr)
        return None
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
        return None
    return Workspace(
        wt, feat, integ, existing, source, revision, previous_dispatch, same_legacy_ticket, unconfirmed_reuse
    )


def prepare_workspace(a, top, target, authority):
    wt, revision = target.path, target.revision
    plan = [] if target.integration_exists else [("git", "branch", target.integration, revision)]
    plan.append(("git", "worktree", "add", "-b", target.branch, str(wt), revision))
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
                return False
    return True
