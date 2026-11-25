"""T006：节点必需结构（CHANGELOG 版本标题、HANDOFF 与 STATE 的模板标题）。"""

from __future__ import annotations

from pathlib import Path

from conftest import SEED, run_script

from devkit.cli import main

TEMPLATE = "modules/_node-template"


def codes(proj: Path) -> list[str]:
    r = run_script(proj, "docs_lint.py", "--root", str(proj))
    return [ln for ln in r.stdout.splitlines() if ln.startswith("E T006")]


def make_node(proj: Path) -> Path:
    node = proj / "modules" / "demo"
    (node / "memory").mkdir(parents=True)
    (node / "spec").mkdir()
    for rel in ("AGENTS.md", "CLAUDE.md", "INDEX.md", "CHANGELOG.md", "HANDOFF.md", "memory/STATE.md", "spec/SPEC.md"):
        src = proj / TEMPLATE / rel
        (node / rel).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    (node / "memory" / "STATE.md").write_text(
        (proj / TEMPLATE / "memory/STATE.md").read_text(encoding="utf-8").replace("{{日期时间}}", "2026-01-01"),
        encoding="utf-8",
    )
    return node


def test_seed_template_passes(proj: Path):
    assert codes(proj) == []
    assert (SEED / TEMPLATE / "CHANGELOG.md").is_file()


def test_complete_node_passes(proj: Path):
    make_node(proj)
    assert codes(proj) == []


def test_changelog_without_version_heading(proj: Path):
    node = make_node(proj)
    (node / "CHANGELOG.md").write_text("# demo 变更记录\n\n## [未发布]\n", encoding="utf-8")
    out = codes(proj)
    assert len(out) == 1 and "CHANGELOG.md" in out[0] and "[X.Y.Z]" in out[0]


def test_handoff_missing_heading(proj: Path):
    node = make_node(proj)
    text = (node / "HANDOFF.md").read_text(encoding="utf-8").replace("## 回退方式", "## 别的")
    (node / "HANDOFF.md").write_text(text, encoding="utf-8")
    out = codes(proj)
    assert len(out) == 1 and "回退方式" in out[0]


def test_state_missing_heading(proj: Path):
    node = make_node(proj)
    st = node / "memory" / "STATE.md"
    st.write_text(st.read_text(encoding="utf-8").replace("## 下一步", "## 之后"), encoding="utf-8")
    out = codes(proj)
    assert len(out) == 1 and "下一步" in out[0]


def test_init_project_passes(tmp_path: Path):
    assert main(["init", str(tmp_path / "p"), "--name", "demo"]) == 0
    r = run_script(tmp_path / "p", "docs_lint.py", "--root", str(tmp_path / "p"))
    assert "T006" not in r.stdout
