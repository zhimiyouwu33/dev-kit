"""在独立工作树组合获准的区域提交。正式线只快进已验证候选。"""

import json
from pathlib import Path

from devkit.core.brownfield import git, pin, require_clean, verify
from devkit.runtime import brownfield_gate as gate
from devkit.runtime import contracts_check, design_gate, docs_lint, ownership, run_tests, tree_to_mermaid


def create(root: Path, destination: Path, base: str, selections: list[str]):
    baseline = pin(root, base)
    designed = (
        design_gate.storage(root).exists()
        or (root / design_gate.LAYOUT).exists()
        or (root / ".devkit/manifest.json").exists()
    )
    if designed:
        design_gate.require_ready(root, baseline)
    problem = gate.check_baseline(root, baseline)
    if problem:
        raise ValueError(problem)
    selected = {}
    for item in selections:
        node, sep, ref = item.partition("=")
        if not sep or node in selected:
            raise ValueError("按 节点=提交 指定各项，一个节点只能选择一次")
        tip = pin(root, ref)
        git(root, "merge-base", "--is-ancestor", baseline, tip)
        ownership.check_delta(root, baseline, tip, node)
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
    verify(destination)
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
    if not record["passed"] or record["revision"] != sha or gate.check_baseline(root, sha):
        raise ValueError("候选缺少通过的联合验收")
    if design_gate.storage(root).exists():
        design_gate.reconcile(root, sha)
    if git(root, "symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("请在接管副本的 main 工作树推进")
    require_clean(root, record["base"])
    git(root, "merge", "--ff-only", sha)
    print(f"main 已快进到 {sha}")
