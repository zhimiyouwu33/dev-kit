import pytest

from devkit.core.manifest import classify, list_files, read_base, save_base, write_manifest


@pytest.mark.parametrize(
    "rel",
    [
        "toolkit/scripts/docs_lint.py",
        "toolkit/generated/skills.json",
        ".claude/skills/devkit-split/SKILL.md",
        ".claude/agents/devkit-reviewer.md",
        ".agents/skills/devkit-split/SKILL.md",
        "githooks/pre-commit",
        ".claude/settings.json",
        "docs/agents/skills.md",
    ],
)
def test_managed(rel):
    assert classify(rel) == "managed"


@pytest.mark.parametrize(
    "rel",
    [
        "docs/NAMING.md",
        "docs/STYLE.md",
        ".gitignore",
        "toolkit/agents.toml",
        "toolkit/skills/foo/SKILL.md",
        "toolkit/agents/foo.md",
    ],
)
def test_merge(rel):
    assert classify(rel) == "merge"


@pytest.mark.parametrize(
    "rel",
    ["AGENTS.md", "CLAUDE.md", "docs/architecture/tree.md", "modules/_node-template/AGENTS.md", "docs/manual/index.md"],
)
def test_scaffold(rel):
    assert classify(rel) == "scaffold"


def test_manifest_excludes_devkit_dir(tmp_path):
    (tmp_path / "AGENTS.md").write_text("x")
    (tmp_path / ".gitignore").write_text("y")
    save_base(tmp_path, ".gitignore")
    path = write_manifest(tmp_path, "1.2.3", {"name": "p"})
    import json

    data = json.loads(path.read_text(encoding="utf-8"))
    assert list(data["files"]) == [".gitignore", "AGENTS.md"]
    assert data["template_version"] == data["devkit_version"] == "1.2.3"
    assert list_files(tmp_path) == [".gitignore", "AGENTS.md"]


def test_base_roundtrip(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/NAMING.md").write_bytes(b"abc")
    save_base(tmp_path, "docs/NAMING.md")
    assert read_base(tmp_path, "docs/NAMING.md") == b"abc"
    assert read_base(tmp_path, "docs/STYLE.md") is None
