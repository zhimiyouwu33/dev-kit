"""在独立工作树组合获准的区域提交。正式线只快进已验证候选。"""

import json
import subprocess
from pathlib import Path

from devkit.core import ticket_selection
from devkit.core.brownfield import git, pin, require_clean, verify
from devkit.runtime import brownfield_gate as gate
from devkit.runtime import contracts_check, design_gate, docs_lint, ownership, run_tests, ticket_gate, tree_to_mermaid
from devkit.runtime import git_assist_lib as lib
from devkit.runtime.region_lock import region_lock


def create(root: Path, destination: Path, base: str, selections: list[str], close=None):
    baseline = pin(root, base)
    designed = (
        design_gate.storage(root).exists()
        or (root / design_gate.LAYOUT).exists()
        or (root / ".devkit/manifest.json").exists()
    )
    if designed:
        design_gate.require_ready(root, baseline)
    mapped = ownership.load(root, baseline) is not None
    problem = gate.check_baseline(root, baseline) if mapped or not designed else None
    if problem:
        raise ValueError(problem)
    selected, lanes = ticket_selection.selections(root, baseline, selections, close)
    for node, tip in selected.items():
        git(root, "merge-base", "--is-ancestor", baseline, tip)
        if mapped or not designed:
            ownership.check_delta(root, baseline, tip, node)
        else:
            nodes, _ = design_gate.treelib.parse_tree_text(design_gate.content(root, baseline, design_gate.TREE))
            if not any(n.id == node for n in nodes) or any(n.id.startswith(node + "/") for n in nodes):
                raise ValueError(f"未批准的叶节点：{node}")
            ownership.check_tree(root, baseline, tip, [f"modules/{node}"])
    destination = destination.resolve()
    if destination.exists() or destination.is_relative_to(root):
        raise ValueError("指定仓库外尚不存在的候选目录")
    git(root, "worktree", "add", "--detach", str(destination), baseline)
    for sha in selected.values():
        git(destination, "merge", "--no-ff", "--no-edit", sha)
    revision = pin(destination, "HEAD")
    path = gate.store(root) / "candidates" / (revision + ".json")
    gate.save(path, {"revision": revision, "base": baseline, "selected": selected, "passed": False})
    closure = {}
    initial = None
    if close and not designed:
        raise ValueError("没有获准的父票及共同旅程")
    if designed:
        design_gate.reconcile(destination, revision)
        plan, _ = design_gate.require(destination, revision, transition_from=baseline)
        initial = candidate_identity(destination, revision, selected)
        closure = ticket_gate.candidate(destination, baseline, revision, plan, selected, close)
        if closure:
            closure["tests"] = design_gate.run_scopes(destination, [closure["journey"]], strict=True)
        regional_tests = design_gate.local_checks(destination, plan)
        design_gate.run_scopes(destination, plan.get("candidate_tests", []))
    if mapped or not designed:
        verify(destination)
    else:
        design_gate.check_journeys(destination, plan)
    # 共同旅程和整个候选的测试各自有回执。避免把一个旅程的通过当作全量验收。
    full = run_tests.run(destination, [])
    print("\n".join(full.lines))
    if full.code or not full.counts or not full.counts["passed"]:
        raise ValueError("联合候选的全量测试未通过")
    if (destination / ".devkit/manifest.json").is_file():
        flag = ["--root", str(destination)]
        if docs_lint.main(flag) or contracts_check.main(flag) or tree_to_mermaid.main([*flag, "--check"]):
            raise ValueError("联合候选的文档、契约或拆分树未通过")
    require_clean(destination, revision)
    result = {"revision": revision, "base": baseline, "selected": selected, "passed": True, "full_tests": full.lines}
    if designed:
        design_gate.require_ready(root, baseline)
        if initial != candidate_identity(destination, revision, selected):
            raise ValueError("验证期间设计授权已变化")
        result["design"] = initial
        result["closed"] = closure
        result["regional_tests"] = regional_tests
        if plan.get("_scoped_evidence"):
            result["regional_reviews"] = plan["_scoped_evidence"]
    if lanes:
        ticket_selection.recheck(root, baseline, lanes)
        result["lanes"] = lanes
    gate.save(path, result)
    print(f"联合候选 {revision} 已通过，目录 {destination}")


def candidate_identity(root, revision, selected):
    plan, approval = design_gate.require(root, revision)
    return {
        "approval": approval,
        "areas": {
            node: {"tip": tip, "spec": design_gate.inventory(root, revision)[f"modules/{node}/spec/SPEC.md"][1]}
            for node, tip in selected.items()
        },
        "local": design_gate.local_specs.identity(root, revision, plan, selected),
    }


def promote(root, revision, yes):
    with region_lock(root):
        return _promote(root, revision, yes)


def _promote(root, revision, yes):
    if not yes:
        raise ValueError("批准推进正式线后加 --yes")
    sha = pin(root, revision)
    record = json.loads((gate.store(root) / "candidates" / (sha + ".json")).read_text())
    if (
        not record["passed"]
        or record["revision"] != sha
        or (ownership.load(root, sha) is not None and gate.check_baseline(root, sha))
    ):
        raise ValueError("候选缺少通过的联合验收")
    ticket_selection.recheck(root, record["base"], record.get("lanes", {}))
    if design_gate.storage(root).exists() or (root / design_gate.LAYOUT).exists():
        design_gate.require_ready(root, record["base"])
        design_gate.reconcile(root, sha)
        for tip in record["selected"].values():
            git(root, "merge-base", "--is-ancestor", tip, sha)
        plan, _ = design_gate.require(root, sha, transition_from=record["base"])
        if "regional_reviews" in record and record["regional_reviews"] != plan.get("_scoped_evidence", {}):
            raise ValueError("候选定点审核或私有成果不一致，需重验")
        closure = record.get("closed", {})
        expected = ticket_gate.candidate(root, record["base"], sha, plan, record["selected"], closure.get("parent"))
        if expected != {k: v for k, v in closure.items() if k != "tests"} or (expected and not closure.get("tests")):
            raise ValueError("候选父票与共同验收不一致")
        if record.get("design") != candidate_identity(root, sha, record["selected"]):
            raise ValueError("候选设计或区域版本不一致，需重验")
    if git(root, "symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("请在接管副本的 main 工作树推进")
    require_clean(root, record["base"])
    git(root, "merge", "--ff-only", sha)
    print(f"main 已快进到 {sha}")


def advance(root, node):
    from devkit.runtime.region_lock import region_lock

    with region_lock(root):
        _advance_candidate(root, node)


def _advance_candidate(root, node):
    """只将已验收、已纳入当前 main 的区域分支快进，保留未合并工作。"""
    revision = pin(root, "main")
    require_clean(root, revision)
    if git(root, "symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("请在 main 工作树同步区域")
    directory = gate.store(root) / "candidates"
    # Only receipts on the first-parent integration line count, not an arbitrary merged side tip.
    record = None
    for sha in git(root, "rev-list", "--first-parent", revision).splitlines():
        path = directory / (sha + ".json")
        if path.is_file():
            rec = json.loads(path.read_text())
            if rec.get("passed") and rec["revision"] == sha:
                record = rec
                break
    if not record:
        raise ValueError("当前 main 没有可达的联合验收候选")
    branch = ownership.region(root, node, revision)
    previous = pin(root, branch)
    trees = lib.worktrees(root)
    feature = lib.feat_branch(node)
    if branch in trees:
        raise ValueError("区域分支正在检出，请先完成接回")
    selected = record["selected"]
    if "design" in record and record["design"] != candidate_identity(root, record["revision"], selected):
        raise ValueError("联合候选授权已变化")
    if lib.ref_exists("refs/heads/" + feature, root):
        git(root, "merge-base", "--is-ancestor", pin(root, feature), revision)
        if feature in trees and not lib.is_clean(trees[feature]):
            raise ValueError("当前施工工作树有未提交改动")
    if node not in selected or record["revision"] != revision:
        plan = design_gate.require_ready(root, revision)
        if record.get("design") != candidate_identity(root, record["revision"], selected):
            raise ValueError("历史候选的公共设计或依据已变化")
        if feature in trees or lib.ref_exists("refs/heads/" + feature, root):
            raise ValueError("区域仍有在途施工，不能自动同步")
        if not plan or node not in {
            n.id for n in design_gate.treelib.parse_tree_text(design_gate.content(root, revision, design_gate.TREE))[0]
        }:
            raise ValueError("节点未获当前批准")
        git(root, "merge-base", "--is-ancestor", previous, record["revision"])
    from devkit.core import update_regions

    group = [a for a in update_regions.inventory(root, revision) if a.branch == branch]
    current = next((a for a in group if a.node == node and a.tip == previous), None)
    if current is None:
        raise ValueError("区域与原始盘点不一致")
    advance_verified(root, revision, current, group, infrastructure=False)
    print(f"{branch} 已快进到 {revision}，可执行 devkit git tidy 清理已合并工作树")


def advance_verified(root, base, expected, siblings, *, infrastructure=True):
    """Caller holds the common region lock. Git verifies every known feature and main atomically."""
    from devkit.core import update_regions

    if infrastructure:
        update_regions.require_verified(root, base)
        if not update_regions.proves_infrastructure(root, expected.tip, base):
            candidate = gate.store(root) / "candidates" / (base + ".json")
            record = json.loads(candidate.read_text()) if candidate.is_file() else {}
            if record.get("revision") != base or record.get("passed") is not True:
                raise ValueError("缺少从区域前驱到当前固定提交的纯基础设施或联合候选回执")
            fresh = [a for a in update_regions.inventory(root, base) if a.branch == expected.branch]
            if fresh != siblings:
                raise ValueError("区域盘点已变化")
            return _advance_candidate(root, expected.node)
    else:
        require_clean(root, base)
    fresh = update_regions.inventory(root, base)
    group = [a for a in fresh if a.branch == expected.branch]
    if group != siblings or not group or any(not a.eligible for a in group):
        raise ValueError(f"{expected.branch} 盘点已变化，请重新核对在途、工作树和提交")
    previous = expected.tip
    if not lib.is_ancestor(previous, base, root):
        raise ValueError("区域含未合并提交")
    guards = {lib.feat_branch(a.node): "0" * len(base) for a in group}
    for a in group:
        guards.update(a.features)
    lines = [
        "start",
        f"verify refs/heads/main {base}",
        *(f"verify refs/heads/{r} {v}" for r, v in guards.items()),
        f"update refs/heads/{expected.branch} {base} {previous}",
        "prepare",
        "commit",
    ]
    proc = subprocess.run(
        ["git", "update-ref", "--stdin"], cwd=root, input="\n".join(lines) + "\n", capture_output=True, text=True
    )
    if proc.returncode:
        raise ValueError(f"区域引用已变化：{proc.stderr.strip()}")
