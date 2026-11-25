"""骨架门禁：devkit skeleton check 打 tag，spawn 在没有骨架 tag 时拒绝。"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from conftest import git, run_script
from test_spawn import TREE

from devkit.cli import main


@pytest.fixture
def inited(tmp_path: Path) -> Path:
    """init 出的项目，带一个通过的测试，已提交。"""
    d = tmp_path / "demo"
    assert main(["init", str(d), "--name", "示例项目"]) == 0
    (d / "tests").mkdir()
    (d / "tests/test_ok.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    for k, v in (("user.name", "test"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
        git(d, "config", k, v)
    commit(d, "chore: init")
    return d


def commit(d: Path, msg: str) -> None:
    git(d, "add", "-A")
    git(d, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", msg)


def check(d: Path) -> int:
    return main(["skeleton", "check", "--root", str(d)])


def tags(d: Path) -> list[str]:
    return git(d, "tag", "--list", "skeleton/*").stdout.split()


def test_dirty_tree_rejected(inited: Path, capsys):
    (inited / "dirty.txt").write_text("x", encoding="utf-8")
    assert check(inited) == 1
    assert "未提交" in capsys.readouterr().err
    assert tags(inited) == []


def test_failing_tests_no_tag(inited: Path, capsys):
    (inited / "tests/test_bad.py").write_text("def test_bad():\n    assert False\n", encoding="utf-8")
    commit(inited, "test: add failing")
    assert check(inited) == 1
    assert "测试" in capsys.readouterr().err
    assert tags(inited) == []


def test_pass_creates_tag_and_repeat_skips(inited: Path, capsys):
    assert check(inited) == 0
    short = git(inited, "rev-parse", "--short", "HEAD").stdout.strip()
    assert tags(inited) == [f"skeleton/{short}"]
    assert git(inited, "cat-file", "-t", f"skeleton/{short}").stdout.strip() == "tag"
    capsys.readouterr()
    assert check(inited) == 0
    assert "已存在" in capsys.readouterr().out
    assert git(inited, "status", "--porcelain").stdout == ""


def add_tree(repo: Path) -> None:
    (repo / "docs/architecture/tree.md").write_text(TREE.format(status="已确认"), encoding="utf-8")
    for node in ["kernel", "domains/billing", "domains/billing/invoices"]:
        shutil.copytree(repo / "modules/_node-template", repo / "modules" / node, dirs_exist_ok=True)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "docs: add split tree")


def test_spawn_rejected_without_tag(repo: Path):
    add_tree(repo)
    r = run_script(repo, "spawn.py", "kernel")
    assert r.returncode == 1
    assert "devkit skeleton check" in r.stderr
    assert "feat/kernel" not in git(repo, "branch", "--list").stdout


def test_spawn_dry_run_only_hints(repo: Path):
    add_tree(repo)
    r = run_script(repo, "spawn.py", "kernel", "--dry-run")
    assert r.returncode == 0, r.stderr
    assert "devkit skeleton check" in r.stdout


def test_spawn_passes_with_tag_on_ancestor(repo: Path):
    add_tree(repo)
    git(repo, "tag", "-a", "skeleton/abc", "-m", "s")
    (repo / "note.txt").write_text("later commit", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "docs: later")
    r = run_script(repo, "spawn.py", "kernel")
    assert r.returncode == 0, r.stderr
    assert "警告" not in r.stderr


def test_tag_not_on_base_ancestry_does_not_count(repo: Path):
    add_tree(repo)
    git(repo, "checkout", "-q", "-b", "side")
    (repo / "side.txt").write_text("x", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "docs: side")
    git(repo, "tag", "-a", "skeleton/side", "-m", "s")
    git(repo, "checkout", "-q", "main")
    assert run_script(repo, "spawn.py", "kernel").returncode == 1


def test_spawn_force_bypasses_with_warning(repo: Path):
    add_tree(repo)
    r = run_script(repo, "spawn.py", "kernel", "--force")
    assert r.returncode == 0, r.stderr
    assert "警告" in r.stderr and "骨架" in r.stderr
