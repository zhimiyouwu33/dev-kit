"""在独立工作树组合获准的区域提交。正式线只快进已验证候选。"""

import json
from pathlib import Path

from devkit.core.brownfield import git, pin, require_clean, verify
from devkit.runtime import brownfield_gate as gate
from devkit.runtime import contracts_check, design_gate, docs_lint, ownership, run_tests, tree_to_mermaid
from devkit.runtime import git_assist_lib as lib


def create(root: Path, destination: Path, base: str, selections: list[str]):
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
    selected = {}
    for item in selections:
        node, sep, ref = item.partition("=")
        if not sep or node in selected:
            raise ValueError("按 节点=提交 指定各项，一个节点只能选择一次")
        tip = pin(root, ref)
        git(root, "merge-base", "--is-ancestor", baseline, tip)
        if mapped or not designed:
            ownership.check_delta(root, baseline, tip, node)
        else:
            nodes, _ = design_gate.treelib.parse_tree_text(design_gate.content(root, baseline, design_gate.TREE))
            if not any(n.id == node for n in nodes) or any(n.id.startswith(node + "/") for n in nodes):
                raise ValueError(f"未批准的叶节点：{node}")
            ownership.check_tree(root, baseline, tip, [f"modules/{node}"])
        selected[node] = tip
    destination = destination.resolve()
    if destination.exists() or destination.is_relative_to(root):
        raise ValueError("指定仓库外尚不存在的候选目录")
    git(root, "worktree", "add", "--detach", str(destination), baseline)
    for sha in selected.values():
        git(destination, "merge", "--no-ff", "--no-edit", sha)
    revision = pin(destination, "HEAD")
    path = gate.store(root) / "candidates" / (revision + ".json")
    gate.save(path, {"revision": revision, "base": baseline, "selected": selected, "passed": False})
    if designed:
        design_gate.reconcile(destination, revision)
        plan, _ = design_gate.require(destination, revision)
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
    gate.save(
        path, {"revision": revision, "base": baseline, "selected": selected, "passed": True, "full_tests": full.lines}
    )
    print(f"联合候选 {revision} 已通过，目录 {destination}")


def promote(root, revision, yes):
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
    if design_gate.storage(root).exists():
        design_gate.reconcile(root, sha)
    if git(root, "symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("请在接管副本的 main 工作树推进")
    require_clean(root, record["base"])
    git(root, "merge", "--ff-only", sha)
    print(f"main 已快进到 {sha}")


def advance(root, node):
    """只将已验收、已纳入当前 main 的区域分支快进，保留未合并工作。"""
    revision = pin(root, "main")
    require_clean(root, revision)
    if git(root, "symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("请在 main 工作树同步区域")
    record = json.loads((gate.store(root) / "candidates" / (revision + ".json")).read_text())
    if not record.get("passed") or record["revision"] != revision or node not in record["selected"]:
        raise ValueError("当前 main 缺少该区域的联合候选回执")
    branch = ownership.region(root, node, revision)
    previous = pin(root, branch)
    if branch in lib.worktrees(root):
        raise ValueError("区域分支正在某个工作树检出，请先完成接回")
    git(root, "merge-base", "--is-ancestor", previous, revision)
    git(root, "update-ref", "refs/heads/" + branch, revision, previous)
    print(f"{branch} 已快进到 {revision}，可执行 devkit git tidy 清理已合并工作树")
