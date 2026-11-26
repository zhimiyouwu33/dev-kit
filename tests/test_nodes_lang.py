"""node add 带语言叠加层：节点名占位符、登记函数的 plan/post（ADR 0021）。"""

from __future__ import annotations

from pathlib import Path

import pytest
from test_templates import make_overlay

from devkit.cli import main
from devkit.core import registrars, templates
from devkit.core.registrars import NodeError, NodeNames


class FakeReg:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.seen: list[NodeNames] = []

    def plan(self, root: Path, names: NodeNames) -> dict[str, str]:
        if self.fail:
            raise NodeError("找不到 packages 段落")
        self.seen.append(names)
        return {"pyproject.toml": f'name = "x"\npackages = ["{names.module}"]\n'}

    def post(self, root: Path) -> list[str]:
        return ["提示：已运行 fake sync"]


@pytest.fixture
def proj(tmp_path: Path, monkeypatch) -> Path:
    monkeypatch.setattr(templates, "LANG_ROOT", make_overlay(tmp_path / "lang"))
    d = tmp_path / "todo"
    assert main(["init", str(d), "--name", "示例", "--lang", "fake"]) == 0
    return d


def snap(root: Path) -> dict[str, bytes]:
    return {
        p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts
    }


def add(proj: Path) -> int:
    return main(["node", "add", "domains/todo", "--type", "领域", "--desc", "待办", "--root", str(proj)])


def test_placeholders_and_registrar(proj: Path, monkeypatch, capsys):
    reg = FakeReg()
    monkeypatch.setitem(registrars.REGISTRARS, "fake", reg)
    assert add(proj) == 0
    out = capsys.readouterr().out
    assert "提示：已运行 fake sync" in out
    assert reg.seen == [NodeNames("domains/todo", "todo_domains_todo", "@todo/domains-todo")]
    init = proj / "modules/domains/todo/src/todo_domains_todo/__init__.py"
    assert init.read_text(encoding="utf-8") == "# @todo/domains-todo\n"
    assert 'packages = ["todo_domains_todo"]' in (proj / "pyproject.toml").read_text(encoding="utf-8")


def test_plan_error_writes_nothing(proj: Path, monkeypatch, capsys):
    monkeypatch.setitem(registrars.REGISTRARS, "fake", FakeReg(fail=True))
    before = snap(proj)
    assert add(proj) == 1
    assert "packages" in capsys.readouterr().err
    assert snap(proj) == before


def test_name_placeholder_without_slug_errors(tmp_path: Path, capsys):
    d = tmp_path / "demo"
    assert main(["init", str(d), "--name", "n"]) == 0
    (d / "modules/_node-template/x.md").write_text("{{节点包名}}\n", encoding="utf-8")
    before = snap(d)
    assert main(["node", "add", "domains/a", "--type", "领域", "--root", str(d)]) == 1
    assert "slug" in capsys.readouterr().err
    assert snap(d) == before


def test_lang_without_slug_is_rejected(tmp_path):
    import json

    from devkit.core import nodes
    from devkit.core.init import init_project

    proj = tmp_path / "proj"
    init_project(proj, "示例")
    mf = proj / ".devkit/manifest.json"
    data = json.loads(mf.read_text(encoding="utf-8"))
    data["options"]["lang"] = "python"
    mf.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(nodes.NodeError, match="slug"):
        nodes.add_node(proj, "domains/todo", "领域", [], "待办", [])
    assert not (proj / "modules/domains/todo").exists()


def test_child_node_is_registered_in_parent_index(tmp_path):
    from devkit.core import nodes
    from devkit.core.init import init_project

    proj = tmp_path / "proj"
    init_project(proj, "示例")
    assert nodes.add_node(proj, "domains/billing", "领域", [], "计费", []).failed == []
    res = nodes.add_node(proj, "domains/billing/invoices", "领域", [], "发票", [])
    assert res.failed == []
    idx = (proj / "modules/domains/billing/INDEX.md").read_text(encoding="utf-8")
    assert "| invoices/INDEX.md | 子节点 domains/billing/invoices 的文档索引 |" in idx
