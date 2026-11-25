"""git 助手的 checkpoint 与 tag 动作（ADR 0018）。只用标准库。"""

from __future__ import annotations

import re
from pathlib import Path

try:
    from . import commitmsg_check
    from . import git_assist_lib as lib
except ImportError:
    import commitmsg_check
    import git_assist_lib as lib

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
    reason = commitmsg_check.check_message(message)
    if reason:
        return lib.fail(f"拒绝：提交信息不合格：{reason}", "示例：feat(domains/billing): add csv export")
    prefix = f"modules/{node}/"
    outside = [p for p in lib.changed_paths(wt) if not p.startswith(prefix)]
    if outside:
        return lib.fail(f"拒绝：节点目录 {prefix} 之外有改动（{len(outside)} 个）：", lib.clip(outside))
    problem = lib.check_docs(wt)
    if problem:
        return lib.fail(*problem)
    before = lib.head(wt)
    lib.git("add", "--", f"modules/{node}", cwd=wt)
    if not lib.git("diff", "--cached", "--name-only", cwd=wt).stdout.strip():
        return lib.fail(f"没有可提交的改动：{prefix}")
    r = lib.git("commit", "-m", message, cwd=wt)
    if r.returncode != 0:
        lib.git("reset", "-q", "--", f"modules/{node}", cwd=wt)  # 撤销暂存，保留改动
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
