"""git 助手的 push-plan、push 与 tidy 动作（ADR 0018）。只用标准库。

推送只用普通 push；清理只用 worktree remove 与 branch -d，都不带强制选项。
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

try:
    from . import design_gate, dispatch_context, ownership, ticket_lanes
    from . import git_assist_lib as lib
    from .region_lock import region_lock
except ImportError:
    import design_gate
    import dispatch_context
    import git_assist_lib as lib
    import ownership
    import ticket_lanes
    from region_lock import region_lock

MARK = "refs/devkit/pushed"  # 推送成功后记一个本地标记，让 push-plan 不联网也知道哪些 tag 已在远程


def plan(top: Path, remote: str) -> tuple[list[tuple[str, int, bool]], list[str]]:
    """返回 ([(分支, 领先提交数, 是否远程没有)], [远程没有的 tag])。只读本地的远程跟踪信息。"""
    heads = lib.git("for-each-ref", "--format=%(refname:short)", "refs/heads/main", "refs/heads/integ", cwd=top)
    branches: list[tuple[str, int, bool]] = []
    for b in heads.stdout.split():
        tracked = f"refs/remotes/{remote}/{b}"
        known = lib.ref_exists(tracked, top)
        rng = f"{tracked}..{b}" if known else b
        n = int(lib.git("rev-list", "--count", rng, cwd=top).stdout.strip() or 0)
        if n or not known:
            branches.append((b, n, not known))
    tags = lib.git("tag", "--list", cwd=top).stdout.split()
    # skeleton/* 只是本地的骨架门禁记录（NAMING.md），不推到远程
    tags = [t for t in tags if not t.startswith("skeleton/") and not lib.ref_exists(f"{MARK}/{remote}/{t}", top)]
    return branches, tags


def describe(remote: str, branches, tags) -> list[str]:
    if not branches and not tags:
        return [f"{remote}：没有待推送的内容（按本地跟踪信息）"]
    lines = [f"推送计划 -> {remote}（按本地跟踪信息，先 git fetch 可得最新）"]
    if branches:
        lines.append("分支：" + lib.clip([f"{b} +{n}" + ("(远程没有)" if new else "") for b, n, new in branches]))
    if tags:
        lines.append("tag：" + lib.clip(tags))
    return lines


def push_plan(top: Path, remote: str) -> int:
    if not lib.git("remote", "get-url", remote, cwd=top).stdout.strip():
        return lib.fail(f"远程 {remote} 不存在")
    lib.emit(describe(remote, *plan(top, remote)))
    return 0


def push(top: Path, remote: str, yes: bool) -> int:
    if not lib.git("remote", "get-url", remote, cwd=top).stdout.strip():
        return lib.fail(f"远程 {remote} 不存在")
    branches, tags = plan(top, remote)
    lines = describe(remote, branches, tags)
    if not branches and not tags:
        lib.emit(lines)
        return 0
    if not yes:
        return lib.fail(*lines[:3], "未推送：需要用户批准后加 --yes")
    refs = [f"refs/heads/{b}" for b, _, _ in branches] + [f"refs/tags/{t}" for t in tags]
    r = lib.git("push", remote, *refs, cwd=top)
    if r.returncode != 0:
        return lib.fail("推送失败（未做任何强制覆盖）：", *lib.tail(r))
    for t in tags:
        lib.git("update-ref", f"{MARK}/{remote}/{t}", f"refs/tags/{t}", cwd=top)
    lib.emit([f"已推送 {len(branches)} 个分支、{len(tags)} 个 tag -> {remote}"])
    return 0


def _integ_of(feat: str, integs: list[str]) -> str | None:
    """feat/<区域>-... 对应的 integ/<区域>；取最长匹配。"""
    body = feat[len("feat/") :]
    hits = [i for i in integs if body == i[6:] or body.startswith(i[6:] + "-")]
    return max(hits, key=len) if hits else None


def _delete_merged(main_wt: Path, feat: str, integ: str) -> bool:
    """branch -d 以当前 HEAD 判断是否已合并，所以在指向 integ 的临时 worktree 里执行。"""
    tmp = Path(tempfile.mkdtemp(prefix="devkit-tidy-"))
    try:
        if lib.git("worktree", "add", "--detach", str(tmp / "wt"), integ, cwd=main_wt).returncode != 0:
            return False
        return lib.git("branch", "-d", feat, cwd=tmp / "wt").returncode == 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        lib.git("worktree", "prune", cwd=main_wt)


def _remove_empty_ticket_container(main_wt: Path, node: str, actual_parent: Path, identity) -> bool:
    """Remove only a still-identical empty container recorded when Kit created it."""
    worktree_root = main_wt.parent / f"{main_wt.name}-wt"
    container = worktree_root / node.replace("/", "-")
    try:
        if actual_parent != container or dispatch_context.directory_identity(worktree_root) is None:
            return False
        return dispatch_context.remove_owned_empty_directory(container, identity)
    except OSError:
        return False


def tidy(top: Path) -> int:
    with region_lock(top):
        return _tidy(top)


def _tidy(top: Path) -> int:
    main_wt = lib.main_worktree(top)
    integs = lib.git("for-each-ref", "--format=%(refname:short)", "refs/heads/integ", cwd=top).stdout.split()
    removed, kept = [], []
    ticket_containers = {}
    for feat, wt in lib.worktrees(top).items():
        if not feat.startswith(("feat/", "change/")):
            continue
        legacy_owner = None
        ticket_node = None
        ticket_side = False
        container_identity = None
        integ = _integ_of(feat, integs) if feat.startswith("feat/") else None
        pointer = dispatch_context.current(wt)
        if pointer:
            try:
                _, record = ticket_lanes.read_pointer(wt)
                node = record["node"]
                ticket_node = node
                ticket_side = bool(record.get("side"))
                container_identity = record.get("container_identity")
                actual = ticket_lanes.branch(node, record["ticket"]) if record.get("side") else lib.feat_branch(node)
                integ = ownership.region(top, node, "main")
                if actual != feat or not ticket_lanes.accepted(top, "main", node, lib.head(wt), feat, pointer):
                    kept.append(f"{feat}：当前派发尚未接回，保留")
                    continue
            except (KeyError, TypeError, ValueError, OSError):
                kept.append(f"{feat}：无法核实派发回执，保留")
                continue
        elif feat.startswith("change/") or dispatch_context.missing_pointer(wt):
            kept.append(f"{feat}：缺少固定派发指针，保留")
            continue
        else:
            listing = lib.git("show", "main:" + design_gate.TREE, cwd=main_wt)
            if listing.returncode:
                kept.append(f"{feat}：固定 main 树中缺少拆分证据，保留")
                continue
            try:
                nodes, _ = design_gate.treelib.parse_tree_text(listing.stdout)
            except (ValueError, TypeError):
                kept.append(f"{feat}：固定 main 树的拆分证据无法解析，保留")
                continue
            owners = [n.id for n in nodes if lib.feat_branch(n.id) == feat]
            if len(owners) != 1:
                kept.append(f"{feat}：固定 main 树无法确认施工节点，保留")
                continue
            legacy_owner = owners[0]
            integ = ownership.region(top, legacy_owner, "main")
        if wt == main_wt:
            kept.append(f"{feat}：是主工作区，保留")
        elif integ is None:
            kept.append(f"{feat}：找不到对应的 integ 分支，保留")
        elif not lib.is_clean(wt):
            kept.append(f"{feat}：工作区有未提交改动，保留")
        elif not lib.is_ancestor(feat, integ, top):
            kept.append(f"{feat}：尚未并入 {integ}，保留")
        elif legacy_owner and not (
            ticket_lanes.accepted(top, "main", legacy_owner, lib.head(wt), feat)
            or _direct_integration_accepted(top, wt, legacy_owner, feat, lib.head(wt), integ)
        ):
            kept.append(f"{feat}：缺少已验证的直接集成或候选接回凭证，保留")
            continue
        elif lib.git("worktree", "remove", str(wt), cwd=main_wt).returncode != 0:
            kept.append(f"{feat}：移除 worktree 失败，保留")
        else:
            if ticket_side and ticket_node:
                key = (ticket_node, wt.parent)
                ticket_containers[key] = container_identity or ticket_containers.get(key)
            if not _delete_merged(main_wt, feat, integ):
                kept.append(f"{feat}：worktree 已移除，但分支未能删除")
            else:
                removed.append(feat)
    released = []
    for (node, actual_parent), identity in sorted(ticket_containers.items()):
        if _remove_empty_ticket_container(main_wt, node, actual_parent, identity):
            released.append(node)
        else:
            container = actual_parent
            if container.exists() or container.is_symlink():
                kept.append(f"{node}：双票容器非空或路径无法核实，保留")
    lines = [f"已清理 {len(removed)} 个：{lib.clip(removed)}" if removed else "没有可清理的"]
    if released:
        lines.append(f"已释放空双票容器 {len(released)} 个：{lib.clip(released)}")
    lib.emit(lines + kept)
    return 0


def _direct_integration_accepted(top: Path, worktree: Path, node: str, branch: str, tip: str, target: str) -> bool:
    try:
        saved = dispatch_context.direct_integration(worktree)
        if not saved:
            return False
        record = saved[1]
        if (record.get("node"), record.get("branch"), record.get("feature_tip"), record.get("target")) != (
            node,
            branch,
            tip,
            target,
        ):
            return False
        target_sha = record.get("target_sha", "")
        if not lib.ref_exists(target_sha + "^{commit}", top):
            return False
        return lib.is_ancestor(tip, target_sha, top) and lib.is_ancestor(target_sha, target, top)
    except (KeyError, TypeError, ValueError, OSError):
        return False
