"""Prepare actual design and runtime baseline receipts for older dispatch fixtures."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import git, run_script

from devkit.cli import main
from devkit.runtime import design_gate, ownership, treelib


def write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def commit(root: Path, message: str) -> str:
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD").stdout.strip()


def approve_dispatch(repo: Path, *, scope: str | None = None, verify: bool = True) -> str:
    """Synthetic authorship decisions, real commits, approval and verification commands."""
    arch = "docs/architecture/"
    scope = scope or "tests/test_dispatch_baseline.py"
    if not (repo / scope).exists():
        write(
            repo,
            scope,
            "from pathlib import Path\n\ndef test_confirmed_tree():\n"
            "    assert '- 状态：已确认' in Path('docs/architecture/tree.md').read_text()\n",
        )
    nodes, _ = treelib.parse_tree(repo / design_gate.TREE)
    leaves = [n.id for n in nodes if not any(c.id.startswith(n.id + "/") for c in nodes)]
    for node in nodes:
        spec = repo / "modules" / node.id / "spec/SPEC.md"
        text = spec.read_text()
        if "{{" in text or "草稿 / 已确认" in text:
            spec.write_text(f"# {node.id} 的验收规格\n\n- 状态：已确认\n\n检查派发责任与验收范围。\n")
    existing = (repo / ownership.CONFIG).is_file()
    targets = [f"modules/{node}" for node in leaves]
    files = {
        design_gate.OVERVIEW: "# 派发设计\n提交固定节点约束，核对工作树、写域和依赖引用。\n",
        "docs/engineering.md": "# 工程规范\n施工提交只覆盖批准写域，变更公共合同由总包协调。\n",
        "docs/diagrams/context.mmd": "flowchart LR\n    Owner --> Dispatch\n    Dispatch --> Worktree\n",
    }
    plan = (
        f'route = "{"existing" if existing else "new"}"\n'
        'author = "fixture-author"\n'
        f"targets = {json.dumps(targets)}\n"
        'shared = ["docs", "contracts"]\n'
        'boundary_exemption = "旧派发夹具验证 Git 写域和命令编排，未实现跨节点产品调用。"'
        "\n"
        f'scope = "{scope}"\n'
        'architecture = "docs/diagrams/context.mmd"\n'
        'flow = "docs/diagrams/containers.mmd"\n'
        'policy = "docs/engineering.md"\n'
    )
    if existing:
        files.update(
            {
                arch + "as-is.md": "# 旧计费路径\n保留 legacy 下已存在的源文件与速率入口。\n",
                arch + "migration.md": "# 保留现有目录\n在批准的 legacy 与 tests 路径内推进，以原入口验证。\n",
            }
        )
        plan += f'as_is = "{arch}as-is.md"\nmigration = "{arch}migration.md"\n'
    files[design_gate.LAYOUT] = plan
    for path, contents in files.items():
        write(repo, path, contents)
    result = run_script(repo, "tree_to_mermaid.py")
    assert result.returncode == 0, result.stderr

    index = repo / "docs/INDEX.md"
    rows = [path for path in (*files, design_gate.REVIEW) if path not in index.read_text()]
    with index.open("a", encoding="utf-8") as stream:
        stream.write("\n")
        for path in rows:
            stream.write(f"| {path} | 派发设计输入 | 派发前 | 有效 | 2026-11-26 |\n")
    revision = commit(repo, "docs: describe dispatch fixture")
    _, _, fingerprint = design_gate.snapshot(repo, revision)
    write(
        repo,
        design_gate.REVIEW,
        'reviewer = "fixture-reviewer"\n'
        f'fingerprint = "{fingerprint}"\n'
        'specification = "pass"\nengineering = "pass"\n'
        'evidence = ["Synthetic fixture decisions; real design verification is executed."]\n'
        'evidence_files = ["docs/architecture/00-overview.md"]\n',
    )
    reviewed = commit(repo, "docs: record fixture approval evidence")
    args = ["--root", str(repo)]
    assert main(["design", "approve", *args, "--decision", "dispatch fixture approval"]) == 0
    if verify:
        assert main(["design", "verify", *args]) == 0
    return reviewed
