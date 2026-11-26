"""语言叠加层：slug、叠加与覆盖规则、项目级占位符（ADR 0021）。"""

from __future__ import annotations

import filecmp
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.core import templates
from devkit.core.init import _copy_tree
from devkit.core.templates import (
    TemplateError,
    available_langs,
    materialize,
    slug_from,
    valid_slug,
)


def make_overlay(root: Path, lang: str = "fake") -> Path:
    """在 root/<lang> 下建一个假叠加层，返回 lang_root（root）。"""
    o = root / lang
    (o / "modules/_node-template/src/{{节点模块名}}").mkdir(parents=True)
    (o / "AGENTS.md").write_text("# {{项目名}} {{项目标识}} {{项目包名}}\n", encoding="utf-8")
    (o / "pyproject.toml").write_text('name = "{{项目标识}}"\n', encoding="utf-8")
    (o / "biome.json").write_text('{"v": 1}\n', encoding="utf-8")
    (o / "modules/_node-template/src/{{节点模块名}}/__init__.py").write_text("# {{节点包名}}\n", encoding="utf-8")
    (root / "_private").mkdir(exist_ok=True)
    (root / "afile").write_text("x", encoding="utf-8")
    return root


@pytest.fixture
def lang_root(tmp_path: Path) -> Path:
    return make_overlay(tmp_path / "lang")


def test_slug_from():
    assert slug_from("My_Demo.App") == "my-demo-app"
    assert slug_from("demo") == "demo"
    assert slug_from("示例项目") is None
    assert slug_from("123") is None


def test_valid_slug():
    assert valid_slug("a-b1")
    for bad in ("", "A", "1a", "a--b", "a-", "a_b"):
        assert not valid_slug(bad)


def test_available_langs(lang_root: Path):
    assert available_langs(lang_root) == ["fake"]
    assert available_langs(lang_root / "nope") == []


def test_overlay_adds_and_overrides(tmp_path: Path, lang_root: Path):
    dest = tmp_path / "out"
    materialize(dest, "示例", "2026-01-01", "fake", "my-app", lang_root=lang_root)
    assert (dest / "AGENTS.md").read_text(encoding="utf-8") == "# 示例 my-app my_app\n"
    assert (dest / "pyproject.toml").read_text(encoding="utf-8") == 'name = "my-app"\n'
    assert (dest / "docs/NAMING.md").is_file()
    # 下划线开头的路径原样保留，不渲染
    assert (dest / "modules/_node-template/src/{{节点模块名}}/__init__.py").read_text(
        encoding="utf-8"
    ) == "# {{节点包名}}\n"


def test_overlay_cannot_override_other_base_file(tmp_path: Path, lang_root: Path):
    (lang_root / "fake/docs").mkdir()
    (lang_root / "fake/docs/NAMING.md").write_text("x", encoding="utf-8")
    with pytest.raises(TemplateError, match="docs/NAMING.md"):
        materialize(tmp_path / "out", "n", "2026-01-01", "fake", "a", lang_root=lang_root)


def test_no_lang_is_byte_identical(tmp_path: Path):
    a, b = tmp_path / "a", tmp_path / "b"
    materialize(a, "示例", "2026-01-01")
    _copy_tree(templates.BASE_ROOT, b, "示例", "2026-01-01")
    cmp = filecmp.dircmp(a, b)
    assert not (cmp.left_only or cmp.right_only or cmp.diff_files)
    for sub in cmp.subdirs.values():
        assert not (sub.left_only or sub.right_only or sub.diff_files)


def test_unknown_overlay_dir(tmp_path: Path, lang_root: Path):
    with pytest.raises(TemplateError):
        materialize(tmp_path / "out", "n", "2026-01-01", "nope", "a", lang_root=lang_root)


def test_cli_unknown_lang(tmp_path: Path, capsys):
    assert main(["init", str(tmp_path / "x"), "--name", "n", "--lang", "zzz"]) == 1
    assert "可用语言" in capsys.readouterr().err
