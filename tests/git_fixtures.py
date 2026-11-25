"""git 助手测试共用的夹具与辅助函数（从 test_git_assist.py 拆出，保持每个文件不超过 250 行）。"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from conftest import git, run_script
from test_spawn import prepare

from devkit.runtime import git_assist

NODE = "domains/billing"
FEAT, INTEG = "feat/domains-billing", "integ/domains"


@pytest.fixture
def ctx(repo: Path):
    """已派发 domains/billing 的仓库；返回 (主仓库, 节点 worktree)。"""
    prepare(repo)
    shutil.rmtree(repo / "modules/domains/billing/invoices")  # 子节点会让文档检查要求登记索引，这里用不到
    tree = repo / "docs/architecture/tree.md"
    tree.write_text("".join(x for x in tree.read_text(encoding="utf-8").splitlines(True) if "invoices" not in x))
    (repo / "tests").mkdir()
    (repo / "tests" / "test_ok.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "test: add smoke test")
    assert run_script(repo, "spawn.py", NODE).returncode == 0
    return repo, repo.parent / "proj-wt" / "domains-billing"


def ga(repo: Path, *args: str, capsys=None):
    rc = git_assist.main(["--root", str(repo), *args])
    out = capsys.readouterr() if capsys else None
    return rc, out


def write(wt: Path, rel: str, text: str) -> None:
    p = wt / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def commit_all(wt: Path, msg: str) -> None:
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", msg)


def rev(repo: Path, ref: str) -> str:
    return git(repo, "rev-parse", ref).stdout.strip()


def lines(cap) -> int:
    return len((cap.out + cap.err).strip().splitlines())
