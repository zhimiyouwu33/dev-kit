"""devkit rollback：按 ADR 0010 做前进式回退（恢复目录、写新补丁版本、验收、合并、打 tag）。"""

from __future__ import annotations

import datetime
from pathlib import Path

from devkit.core import lockfile
from devkit.core import release as rel
from devkit.core.rollback_plan import Plan, bind_paths, closure, find_release, ver_key
from devkit.runtime import git_assist_lib as lib
from devkit.runtime import git_assist_ops as ops
from devkit.runtime import ownership

SHARED = ("contracts", "modules/integration")


def next_patch(version: str) -> str:
    a, b, c = ver_key(version)
    return f"{a}.{b}.{c + 1}"


def branch_name(node: str, target: str) -> str:
    return f"rollback/{node.replace('/', '-')}-{target}"


def shared_paths(root: Path, ref: str) -> list[str]:
    """目标发布里存在的共享目录（不属于任何节点）。"""
    return [p for p in SHARED if lib.git("cat-file", "-e", f"{ref}:{p}", cwd=root).returncode == 0]


def restore(root: Path, source: str, path: str) -> str | None:
    r = lib.git("--literal-pathspecs", "restore", f"--source={source}", "--staged", "--worktree", "--", path, cwd=root)
    return None if r.returncode == 0 else f"恢复 {path} 失败：" + " ".join(lib.tail(r))


def print_plan(plan: Plan, branch: str, new_ver: str, shared: list[str]) -> None:
    print(f"回退计划：{plan.node} -> {plan.target}（目标发布 {plan.release_tag}）")
    print(f"回退分支：{branch}（从 main 建立）")
    for path, rev in sorted(plan.sources.items()):
        print(f"  git restore --source={rev} --staged --worktree -- {path}")
    for path in shared:
        print(f"  git restore --source={plan.release_tag} --staged --worktree {path}")
    print(
        f"新版本：{new_ver}（两次提交：先恢复并验收，再写 release.lock，写 rollback_of: 当前发布，"
        f"restored_from: {plan.release_tag.removeprefix('release/v')}）；"
        f"验收通过后 --no-ff 合并到 main 并打 release/v{new_ver}"
    )


def execute(root: Path, plan: Plan, branch: str, new_ver: str, shared: list[str]) -> int:
    r = lib.git("switch", "-c", branch, "main", cwd=root)
    if r.returncode != 0:
        return lib.fail("建回退分支失败：", *lib.tail(r))
    for path, rev in sorted(plan.sources.items()):
        err = restore(root, rev, path)
        if err:
            return lib.fail(err, f"已停在 {branch}，未合并")
    for path in shared:
        err = restore(root, plan.release_tag, path)
        if err:
            return lib.fail(err, f"已停在 {branch}，未合并")
    paths = []
    if plan.ownership_text is not None:
        (root / ownership.CONFIG).write_text(plan.ownership_text, encoding="utf-8")
        paths.append(ownership.CONFIG)
    err = rel.commit_lock(root, f"chore(rollback): restore {plan.node} to {plan.target}", paths)
    if err:
        return lib.fail(err, f"已停在 {branch}，未合并")
    problems, verified = rel.gate(root, plan.ownership_text)
    if problems:
        return rel.refuse(f"回退后验收未通过，已停在 {branch}，未写 release.lock、未合并 main：", problems)
    current = lockfile.read(root / lockfile.LOCK_NAME)
    lock = lockfile.Lock(
        release=new_ver,
        date=datetime.date.today().isoformat(),
        contracts=rel.contract_versions(root),
        modules={**current.modules, **plan.closure},
        verified_by=verified,
        rollback_of=current.release,
        restored_from=plan.release_tag.removeprefix("release/v"),
    )
    lockfile.write(root / lockfile.LOCK_NAME, lock)
    err = rel.commit_lock(root, f"chore(rollback): release {new_ver} after {plan.node} rollback", [lockfile.LOCK_NAME])
    if err:
        return lib.fail(err, f"已停在 {branch}，未合并")
    return merge_and_tag(root, branch, new_ver)


def merge_and_tag(root: Path, branch: str, new_ver: str) -> int:
    r = lib.git("switch", "main", cwd=root)
    if r.returncode != 0:
        return lib.fail("切回 main 失败：", *lib.tail(r))
    before = lib.head(root)
    msg = f"merge(rollback): {branch.removeprefix('rollback/')} as {new_ver}"
    r = lib.git("merge", "--no-ff", "-m", msg, branch, cwd=root)
    if r.returncode != 0:
        lib.git("merge", "--abort", cwd=root)
        return lib.fail("合并失败，已中止：", *lib.tail(r))
    parents = lib.git("log", "-1", "--format=%P", cwd=root).stdout.split()
    if lib.head(root) == before or len(parents) != 2:
        return lib.fail("合并未能核实（没有产生合并提交）")
    return ops.tag(root, f"release/v{new_ver}", f"rollback release {new_ver}")


def rollback(root: Path, node: str, target: str, with_opt: str | None, yes: bool) -> int:
    node = node.strip("/")
    found = find_release(root, node, target)
    if found is None:
        return lib.fail(f"拒绝：没有发布记录里 {node} 的版本是 {target}（release/v* 的 release.lock）")
    plan = Plan(node, target, found[0], found[1])
    try:
        problems = rel.precheck(root) + closure(root, plan)
    except ValueError as exc:
        return lib.fail(f"拒绝回退：{exc}")
    lock_path = root / lockfile.LOCK_NAME
    if not lock_path.is_file():
        problems.append("当前没有 release.lock，先发布过才能回退")
    for n, v in plan.closure.items():
        if not lib.ref_exists(f"refs/tags/{n}/v{v}", root):
            problems.append(f"节点 tag {n}/v{v} 不存在，无法恢复")
    if problems:
        return rel.refuse("拒绝回退：", problems)
    extra = sorted(set(plan.closure) - {node} - set(rel.parse_nodes_opt(with_opt)))
    if extra:
        names = ",".join(sorted(set(plan.closure) - {node}))
        return rel.refuse(
            "拒绝回退：依赖闭包还包含：" + "、".join(extra),
            [
                f"闭包：{', '.join(plan.closure)}（这些节点要求的契约版本高于目标发布提供的版本）",
                f"建议：devkit rollback {node} --to {target} --with {names} --yes",
            ],
        )
    new_ver = next_patch(lockfile.read(lock_path).release)
    branch = branch_name(node, target)
    for ref, what in ((branch, "分支"), (f"refs/tags/release/v{new_ver}", "tag")):
        if lib.ref_exists(ref, root):
            return lib.fail(f"拒绝：回退{what} {ref} 已存在")
    try:
        bind_paths(root, plan)
    except ValueError as exc:
        return lib.fail(f"拒绝回退：{exc}")
    shared = shared_paths(root, plan.release_tag)
    print_plan(plan, branch, new_ver, shared)
    if not yes:
        print("未加 --yes，只打印计划，没有改动。确认后加 --yes 再执行。")
        return 1
    return execute(root, plan, branch, new_ver, shared)
