"""devkit node add：复制模板、替换占位符、登记拆分树与索引，不动其他文件。"""

from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

from devkit.cli import main


@pytest.fixture
def proj(tmp_path: Path) -> Path:
    d = tmp_path / "demo"
    assert main(["init", str(d), "--name", "示例项目"]) == 0
    return d


def snapshot(root: Path) -> dict[str, str]:
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*"))
        if p.is_file() and ".git" not in p.relative_to(root).parts
    }


def script(proj: Path, name: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(proj / "toolkit/scripts" / name), "--root", str(proj), *args],
        text=True,
        capture_output=True,
    )


def add(proj: Path, *args: str) -> int:
    return main(["node", "add", *args, "--root", str(proj)])


def test_add_domain(proj: Path, capsys):
    before = snapshot(proj)
    code = add(proj, "domains/billing", "--type", "领域", "--deps", "kernel", "--desc", "账单与计费",
               "--uses", "kernel-task-store^0.1", "todo-service^0.2")  # fmt: skip
    assert code == 0, capsys.readouterr().err
    after = snapshot(proj)
    changed = {k for k in before if after.get(k) != before[k]}
    assert changed == {"docs/architecture/tree.md", "docs/INDEX.md"}
    added = {k for k in after if k not in before}
    assert added and all(k.startswith("modules/domains/billing/") for k in added)

    node = proj / "modules/domains/billing"
    assert "# domains/billing SPEC" in (node / "spec/SPEC.md").read_text(encoding="utf-8")
    spec = (node / "spec/SPEC.md").read_text(encoding="utf-8")
    assert "- 契约 kernel-task-store ^0.1\n- 契约 todo-service ^0.2" in spec
    assert "账单与计费" in spec and "{{节点名}}" not in spec
    assert "domains/billing/v0.1.0" in (node / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "{{节点名}}" not in (node / "INDEX.md").read_text(encoding="utf-8")
    # 模板里的下划线文件保持原样
    assert "{{YYYY-MM-DD}}" in (node / "memory/journal/_template.md").read_text(encoding="utf-8")

    tree = (proj / "docs/architecture/tree.md").read_text(encoding="utf-8")
    assert "| domains/billing | 领域 | 账单与计费 | kernel | integ/domains | |" in tree
    assert "domains/{{名称}}" not in tree
    index = (proj / "docs/INDEX.md").read_text(encoding="utf-8")
    assert "| domains/billing | modules/domains/billing/INDEX.md | integ/domains |" in index
    assert "| {{节点名}} |" not in index

    assert script(proj, "docs_lint.py").returncode == 0
    assert script(proj, "tree_to_mermaid.py", "--check").returncode == 0


def test_second_node_appends_rows(proj: Path):
    assert add(proj, "domains/billing", "--type", "领域") == 0
    assert add(proj, "domains/orders", "--type", "领域", "--deps", "kernel") == 0
    tree = (proj / "docs/architecture/tree.md").read_text(encoding="utf-8")
    assert tree.count("| domains/billing |") == 1 and tree.count("| domains/orders |") == 1
    index = (proj / "docs/INDEX.md").read_text(encoding="utf-8")
    assert "| domains/orders | modules/domains/orders/INDEX.md | integ/domains |" in index


@pytest.mark.parametrize(
    ("path", "node_type"),
    [
        ("shells/cli", "领域"),
        ("domains/Billing", "领域"),
        ("domains", "领域"),
        ("domains/a_b", "领域"),
        ("kernel", "外壳"),
    ],
)
def test_bad_path_or_type_rejected(proj: Path, capsys, path: str, node_type: str):
    before = snapshot(proj)
    assert add(proj, path, "--type", node_type) == 1
    assert "E " in capsys.readouterr().err
    assert snapshot(proj) == before


def test_bad_uses_rejected(proj: Path, capsys):
    before = snapshot(proj)
    assert add(proj, "domains/billing", "--type", "领域", "--uses", "todo-service") == 1
    assert "契约名^X.Y" in capsys.readouterr().err
    assert snapshot(proj) == before


def test_duplicate_rejected(proj: Path, capsys):
    assert add(proj, "domains/billing", "--type", "领域") == 0
    before = snapshot(proj)
    assert add(proj, "domains/billing", "--type", "领域") == 1
    assert "已存在" in capsys.readouterr().err
    assert snapshot(proj) == before


def test_check_failure_reported_without_rollback(proj: Path, capsys):
    assert add(proj, "domains/billing", "--type", "领域", "--deps", "domains/ghost") == 1
    assert "tree 检查" in capsys.readouterr().err
    assert (proj / "modules/domains/billing/spec/SPEC.md").is_file()
