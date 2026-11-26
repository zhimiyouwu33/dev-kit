"""节点变更单的公开命令、模板定制和失败回滚。"""

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.commands.change import draft_header

NODE = "domains/billing/invoices"
NAME = "add-export-csv"


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "demo"
    assert main(["init", str(root), "--name", "发票试点"]) == 0
    for node in ("domains/billing", NODE):
        assert main(["node", "add", node, "--type", "领域", "--root", str(root)]) == 0
    return root


def create(root, node=NODE, name=NAME):
    return main(["change", "new", node, name, "--root", str(root)])


def test_create_from_nested_node(project, monkeypatch, capsys):
    changes = project / "modules" / NODE / "changes"
    src = changes / "_template"
    custom = "# 节点自定义 {{需求名}}\r\n\r\n## 说明\r\n- 状态：保留正文原样\r\n"
    (src / "delta.md").write_bytes(custom.encode())
    monkeypatch.chdir(changes)
    capsys.readouterr()
    assert main(["change", "new", NODE, NAME]) == 0
    target = changes / NAME
    assert capsys.readouterr().out.strip() == str((target / "proposal.md").relative_to(project))
    assert sorted(p.name for p in target.iterdir()) == ["delta.md", "proposal.md", "tasks.md"]
    assert (target / "delta.md").read_bytes() == custom.replace("{{需求名}}", NAME).encode()
    proposal = (target / "proposal.md").read_text()
    assert f"# 提案：{NAME}" in proposal and "- 状态：草稿\n" in proposal and "- 确认：\n" in proposal
    assert date.today().isoformat() in proposal
    assert NAME in (target / "tasks.md").read_text()
    (target / "tasks.md").write_text("用户的修改")
    assert create(project) == 1
    assert (target / "tasks.md").read_text() == "用户的修改"


def test_custom_proposal_header():
    body = "## 评审\r\n- 确认：正文示例\r\n- 状态：正文示例\r\n"
    assert draft_header("# 提案\r\n\r\n" + body) == "# 提案\r\n\r\n- 状态：草稿\r\n- 确认：\r\n" + body


@pytest.mark.parametrize(
    ("node", "name"),
    [
        (NODE, "add"),
        (NODE, "edit-field"),
        (NODE, "add-new"),
        (NODE, "../add-csv"),
        (NODE, "add-a/b"),
        (NODE, "add--csv"),
        ("domains/missing", NAME),
        ("../billing", NAME),
        ("/outside", NAME),
    ],
)
def test_invalid_target(project, node, name):
    before = set(project.rglob("*"))
    assert create(project, node, name) == 1
    assert set(project.rglob("*")) == before


def test_incomplete_template(project):
    changes = project / "modules" / NODE / "changes"
    (changes / "_template/tasks.md").unlink()
    assert create(project) == 1
    assert not (changes / NAME).exists()


@pytest.mark.parametrize("location", ["changes", "_template", "tasks.md"])
def test_symlink_cannot_redirect(project, location):
    changes = project / "modules" / NODE / "changes"
    entry = {"changes": changes, "_template": changes / "_template", "tasks.md": changes / "_template/tasks.md"}[
        location
    ]
    outside = project.parent / "outside"
    entry.rename(outside)
    entry.symlink_to(outside)
    assert create(project) == 1
    assert not (changes / NAME).exists() and not (outside / NAME).exists()


def test_existing_empty_directory(project):
    target = project / "modules" / NODE / "changes" / NAME
    target.mkdir()
    assert create(project) == 1
    assert list(target.iterdir()) == []


def test_partial_write_is_cleaned_up(project, monkeypatch):
    target = project / "modules" / NODE / "changes" / NAME
    original = Path.open

    def fail_second_write(path, *args, **kwargs):
        if path == target / "delta.md":
            assert (target / "proposal.md").is_file()
            raise OSError("模拟写入失败")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", fail_second_write)
    assert create(project) == 1
    assert not target.exists()


def test_concurrent_creation(project):
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(create, [project, project])) == [0, 1]
    target = project / "modules" / NODE / "changes" / NAME
    assert sorted(p.name for p in target.iterdir()) == ["delta.md", "proposal.md", "tasks.md"]
