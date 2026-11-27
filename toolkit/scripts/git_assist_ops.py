"""git 助手的 checkpoint 与 tag 动作（ADR 0018）。只用标准库。"""

from __future__ import annotations

import re
from pathlib import Path

try:
    from . import commitmsg_check, dispatch_context, ownership, ticket_lanes
    from . import git_assist_lib as lib
except ImportError:
    import commitmsg_check
    import dispatch_context
    import git_assist_lib as lib
    import ownership
    import ticket_lanes

SEG = r"[a-z0-9][a-z0-9_-]*"
TAG_RES = (
    re.compile(rf"^{SEG}(/{SEG})*/v\d+\.\d+\.\d+$"),  # 节点 tag；release/vX.Y.Z 也满足这一条
    re.compile(r"^skeleton/[0-9a-f]{7,40}$"),
)


def checkpoint(top: Path, node: str, message: str) -> int:
    node = node.strip("/")
    feat = lib.feat_branch(node)
    wt = lib.worktrees(top).get(feat)
    if wt is None:
        return lib.fail(f"拒绝：分支 {feat} 没有被检出，请先 devkit spawn {node} 或切到该分支。")
    if dispatch_context.current(wt):
        ticket_lanes.change_writer(wt, "check", None, "")
    elif dispatch_context.missing_pointer(wt):
        return lib.fail("缺少固定派发依据，不能代表该票提交")
    reason = commitmsg_check.check_message(message)
    if reason:
        return lib.fail(f"拒绝：提交信息不合格：{reason}", "示例：feat(domains/billing): add csv export")
    region = ownership.region(top, node)
    before = lib.head(wt)
    changed = lib.changed_paths(wt)
    try:
        base = ownership.feature_base(wt, region, before) if lib.ref_exists(region, wt) else before
        mapping = ownership.load(wt, base)
        allowed = ownership.roots(mapping, node)
        ownership.check_paths(allowed, changed)
        if mapping is not None:
            ownership.check_delta(wt, base, before, node)
            for path in changed:
                if (wt / path).is_symlink() or not (wt / path).resolve().is_relative_to(wt.resolve()):
                    raise ValueError(f"变更路径含符号链接：{path}")
    except ValueError as exc:
        return lib.fail(f"拒绝：{exc}")
    problem = lib.check_docs(wt)
    if problem:
        return lib.fail(*problem)
    stage_scope = "." if mapping is not None else f"modules/{node}"
    added = lib.git("--literal-pathspecs", "add", "-A", "--", stage_scope, cwd=wt)
    if added.returncode:
        return lib.fail("暂存失败：", *lib.tail(added))
    if mapping is not None:
        try:
            ownership.check_tree(wt, base, lib.git("write-tree", cwd=wt).stdout.strip(), allowed)
        except ValueError as exc:
            return lib.fail(f"拒绝：{exc}")
    if not lib.git("diff", "--cached", "--name-only", cwd=wt).stdout.strip():
        return lib.fail(f"没有可提交的改动：{node}")
    r = lib.git("commit", "-m", message, cwd=wt)
    if r.returncode != 0:
        if mapping is None:
            lib.git("reset", "-q", "--", f"modules/{node}", cwd=wt)
        return lib.fail("提交失败：", *lib.tail(r))
    log = lib.git("log", "-1", "--format=%H%n%s", cwd=wt).stdout.splitlines()
    if not log or log[0] == before or log[1:] != [message.splitlines()[0]]:
        return lib.fail(f"失败：提交未能核实（HEAD 未变化或首行与信息不符），分支 {feat}")
    lib.emit([f"已提交 {log[0][:7]} {log[1]}", f"分支 {feat}"])
    return 0


def tag(top: Path, name: str, message: str | None) -> int:
    if not any(r.match(name) for r in TAG_RES):
        return lib.fail(
            f"拒绝：tag 名 {name} 不合格式",
            "允许：<节点路径>/vX.Y.Z、release/vX.Y.Z、skeleton/<短提交号>",
        )
    if lib.ref_exists(f"refs/tags/{name}", top):
        return lib.fail(f"拒绝：tag {name} 已存在")
    r = lib.git("tag", "-a", name, "-m", message or name, cwd=top)
    if r.returncode != 0:
        return lib.fail("打 tag 失败：", *lib.tail(r))
    lib.emit([f"已打 tag {name} -> {lib.head(top)[:7]}"])
    return 0
