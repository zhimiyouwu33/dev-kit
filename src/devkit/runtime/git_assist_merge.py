"""git 助手的 integrate 与 sync 动作：在分支所在的干净 worktree 里合并（ADR 0018）。只用标准库。"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

try:
    from . import design_gate, dispatch_context, ownership, ticket_gate, ticket_lanes
    from . import git_assist_lib as lib
except ImportError:
    import design_gate
    import dispatch_context
    import git_assist_lib as lib
    import ownership
    import ticket_gate
    import ticket_lanes


def merge_branch(
    top: Path,
    target: str,
    source: str,
    checks: bool,
    test_args: list[str] | None = None,
    pins: tuple[str, str] | None = None,
) -> tuple[bool, list[str]]:
    """把 source 以 --no-ff 并入 target；返回 (成功, 说明行)。

    target 已在某个 worktree 检出就在那里合并（要求干净），否则用临时 worktree。
    冲突：记下文件后 merge --abort。合并后检查失败：回到合并前的提交。
    """
    if not lib.ref_exists(f"refs/heads/{target}", top):
        return False, [f"目标分支 {target} 不存在"]
    if not lib.ref_exists(f"refs/heads/{source}", top):
        return False, [f"来源分支 {source} 不存在"]
    existing = lib.worktrees(top).get(target)
    if existing is not None:
        if not lib.is_clean(existing):
            return False, [f"拒绝：{target} 所在工作区 {existing} 有未提交改动，先处理"]
        return _merge_in(existing, target, source, checks, test_args, pins)
    tmp = Path(tempfile.mkdtemp(prefix="devkit-merge-"))
    try:
        added = lib.git("worktree", "add", str(tmp / "wt"), target, cwd=top)
        if added.returncode != 0:
            return False, ["建临时 worktree 失败：", *lib.tail(added)]
        return _merge_in(tmp / "wt", target, source, checks, test_args, pins)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        lib.git("worktree", "prune", cwd=top)


def _merge_in(
    wt: Path,
    target: str,
    source: str,
    checks: bool,
    test_args: list[str] | None = None,
    pins: tuple[str, str] | None = None,
) -> tuple[bool, list[str]]:
    before = lib.head(wt)
    if pins and before != pins[0]:
        return False, ["目标分支已变化，请重新核对差额"]
    revision = pins[1] if pins else source
    r = lib.git("merge", "--no-ff", "-m", f"merge: {source} into {target}", revision, cwd=wt)
    if r.returncode != 0:
        files = lib.git("diff", "--name-only", "--diff-filter=U", cwd=wt).stdout.split()
        if files and _all_generated(wt, files) and _regenerate(wt):
            return _finish_regenerated(wt, target, source, before, checks, test_args)
        lib.git("merge", "--abort", cwd=wt)
        if files:
            return False, [f"冲突，已中止合并 {source} -> {target}，{target} 未变：", lib.clip(files)]
        return False, [f"合并 {source} -> {target} 失败，已中止：", *lib.tail(r, 1)]
    after = lib.head(wt)
    if after == before:
        ok, lines = _verify(wt, target, source, before, checks, test_args, f"{target} 已包含 {source}，无需合并")
        return ok, lines
    return _verify(wt, target, source, before, checks, test_args, f"已合并 {source} -> {target} ({after[:7]})")


def _verify(wt, target, source, before, checks, test_args, done) -> tuple[bool, list[str]]:
    if checks:
        problem = lib.check_all(wt, test_args)
        if (
            not problem
            and target == "main"
            and (design_gate.storage(wt).exists() or (wt / design_gate.LAYOUT).exists())
        ):
            try:
                design_gate.check_delivery(wt, lib.head(wt))
            except (ValueError, OSError, KeyError) as exc:
                problem = [str(exc)]
        if problem:
            lib.git("reset", "--hard", before, cwd=wt)  # 合并前工作区是干净的，只撤销本次合并
            return False, [f"检查失败，已撤销 {source} -> {target} 的合并：", *problem]
    return True, [done]


GEN_MARKERS = ("由 devkit gen 生成", "由 toolkit/scripts/gen_adapters.py 生成")


def _all_generated(wt: Path, files: list[str]) -> bool:
    """冲突文件是否全部是生成物：文件开头 400 字符内含生成标记（取我方版本判断，避免冲突标记干扰）。"""
    for f in files:
        ours = lib.git("show", f":2:{f}", cwd=wt).stdout[:400]
        if not any(m in ours for m in GEN_MARKERS):
            return False
    return True


def _regenerate(wt: Path) -> bool:
    """接受我方版本后用工作区的 gen_adapters.py 重新生成；成功且无冲突标记返回 True。"""
    gen = wt / "toolkit" / "scripts" / "gen_adapters.py"
    files = lib.git("diff", "--name-only", "--diff-filter=U", cwd=wt).stdout.split()
    if not gen.is_file() or lib.git("checkout", "--ours", "--", *files, cwd=wt).returncode != 0:
        return False
    if lib.run_script(wt, "gen_adapters.py").returncode != 0:
        return False
    for f in files:
        text = (wt / f).read_text(encoding="utf-8", errors="replace") if (wt / f).is_file() else ""
        if any(ln.startswith(("<<<<<<< ", ">>>>>>> ")) for ln in text.splitlines()):
            return False
    return lib.git("add", "-A", cwd=wt).returncode == 0


def _finish_regenerated(wt, target, source, before, checks, test_args) -> tuple[bool, list[str]]:
    if lib.git("commit", "--no-edit", cwd=wt).returncode != 0:
        lib.git("merge", "--abort", cwd=wt)
        return False, [f"生成物冲突重新生成后提交失败，已中止合并 {source} -> {target}"]
    done = f"生成物冲突已重新生成；已合并 {source} -> {target} ({lib.head(wt)[:7]})"
    return _verify(wt, target, source, before, checks, test_args, done)


def integrate(top: Path, node: str, to_main: bool, base: str = "main") -> int:
    node = node.strip("/")
    feat, integ = lib.feat_branch(node), ownership.region(top, node)
    pins = None
    tests = [f"modules/{node}"]
    try:
        tree = lib.worktrees(top).get(feat)
        if tree:
            if dispatch_context.current(tree) and ticket_lanes.read_pointer(tree)[1].get("writer"):
                return lib.fail("具名票需由登记接回人通过联合候选核对停工与实际成果")
        if to_main and (design_gate.storage(top).exists() or lib.ref_exists(f"{base}:{design_gate.LAYOUT}", top)):
            plan, _ = design_gate.require(top, ownership.commit(top, base))
            tickets, parents = ticket_gate.records(top, base, plan)
            groups = [{tickets[t]["node"] for t in children} for _, children in parents.values()]
            bounded = any(t.get("lane") and t["node"] == node for t in tickets.values())
            if bounded or any(len(group) > 1 and node in group for group in groups):
                return lib.fail("有父票的交付须用联合候选核验全部子项；请使用 brownfield candidate --close")
        if to_main and ownership.load(top, base) is not None:
            return lib.fail("存量项目请使用 brownfield candidate 创建联合验收候选")
        dest, tip = ownership.commit(top, integ), ownership.commit(top, feat)
        fork = ownership.feature_base(top, dest, tip)
        policy = ownership.load(top, dest)
        if policy is None and design_gate.storage(top).exists():
            ownership.check_tree(top, fork, tip, [f"modules/{node}"])
            pins = (dest, tip)
        if policy is not None or ownership.load(top, tip) is not None or ownership.load(top, fork) is not None:
            if to_main:
                return lib.fail("存量项目请使用 brownfield candidate 创建联合验收候选")
            if policy is None or ownership.load(top, fork) != policy:
                return lib.fail("区域写域已变化，请同步并重新派发")
            ownership.check_delta(top, fork, tip, node)
            tests = ownership.test_scopes(top, tip, policy, node)
            pins = (dest, tip)
    except ValueError as exc:
        return lib.fail(f"拒绝：{exc}")
    ok, lines = merge_branch(top, integ, feat, checks=True, test_args=tests, pins=pins)
    if not ok:
        return lib.fail(*lines)
    if to_main:
        ok2, lines2 = merge_branch(top, base, integ, checks=True, test_args=["--ignore=modules/integration"])
        if not ok2:
            return lib.fail(*lines, *lines2)
        lines.extend(lines2)
    if not _record_direct_integration(top, tree, node, feat, tip, integ):
        return lib.fail(*lines, "合入已完成，但无法保存接回凭证；工作树保留，请人工核实")
    lib.emit(lines)
    return 0


def _record_direct_integration(top: Path, tree: Path | None, node: str, branch: str, tip: str, target: str) -> bool:
    """Persist proof that the checked Kit integrate action accepted this exact tip."""
    if tree is None:
        return True
    target_sha = ownership.commit(top, target)
    saved = dispatch_context.direct_integration(tree)
    if saved:
        old = saved[1]
        if (
            (old.get("node"), old.get("branch"), old.get("feature_tip"), old.get("target"))
            == (
                node,
                branch,
                tip,
                target,
            )
            and old.get("target_sha")
            and lib.is_ancestor(old["target_sha"], target_sha, top)
        ):
            return True
    try:
        dispatch_context.save_direct_integration(
            tree,
            {"node": node, "branch": branch, "feature_tip": tip, "target": target, "target_sha": target_sha},
        )
    except (OSError, ValueError):
        return False
    return True


def sync(top: Path, node: str | None, base: str = "main") -> int:
    trees = lib.worktrees(top)
    if node:
        feats = [lib.feat_branch(node.strip("/"))]
    else:
        feats = sorted(b for b in trees if b.startswith("feat/"))
    if not feats:
        lib.emit(["没有已检出的 feat 分支"])
        return 0
    results, bad = [], False
    for feat in feats:
        wt = trees.get(feat)
        if wt is None:
            results.append(f"{feat}：未检出，跳过")
            bad = True
        elif dispatch_context.current(wt) or dispatch_context.missing_pointer(wt):
            results.append(f"{feat}：保留固定派发基点，完成当前票后续派")
            bad = True
        elif not lib.is_clean(wt):
            results.append(f"{feat}：工作区有未提交改动，跳过")
            bad = True
        else:
            ok, lines = merge_branch(top, feat, base, checks=False)
            results.append(f"{feat}：{lines[0]}" + ("" if ok else f" {' '.join(lines[1:])}"))
            bad = bad or not ok
    if bad:
        return lib.fail(*results)
    lib.emit(results)
    return 0
