"""沙箱步骤 4：派发节点的正常、重复、未知节点、树未确认、父子节点五种情况。"""

from __future__ import annotations

import shutil
from pathlib import Path

from conftest import git, run_script

TREE = """# 拆分树

- 版本：v0.1
- 状态：{status}

## 节点
| 节点 | 类型 | 职责（一句话） | 依赖契约 | 分支 | 负责 Agent |
|---|---|---|---|---|---|
| kernel | 内核 | 职责 | | integ/kernel | |
| domains/billing | 领域 | 职责 | kernel ^0.1 | integ/domains | |
| domains/billing/invoices | 领域 | 职责 | kernel ^0.1 | integ/domains | |
"""


def prepare(repo: Path, status: str = "已确认") -> Path:
    (repo / "docs/architecture/tree.md").write_text(TREE.format(status=status), encoding="utf-8")
    for node in ["kernel", "domains/billing", "domains/billing/invoices"]:
        shutil.copytree(repo / "modules/_node-template", repo / "modules" / node, dirs_exist_ok=True)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "docs: add split tree")
    git(repo, "tag", "-a", "skeleton/test", "-m", "skeleton")
    return repo


def spawn(repo: Path, *args: str):
    return run_script(repo, "spawn.py", *args)


def test_spawn_creates_branch_and_worktree(repo: Path):
    prepare(repo)
    r = spawn(repo, "domains/billing")
    assert r.returncode == 0, r.stderr
    branches = git(repo, "branch", "--list").stdout
    assert "feat/domains-billing" in branches and "integ/domains" in branches
    assert (repo.parent / "proj-wt" / "domains-billing" / "AGENTS.md").exists()
    assert git(repo, "status", "--porcelain").stdout == "", "派发后主工作区应保持干净"


def test_repeat_spawn_is_rejected(repo: Path):
    prepare(repo)
    assert spawn(repo, "kernel").returncode == 0
    r = spawn(repo, "kernel")
    assert r.returncode == 1
    assert "已存在" in r.stderr


def test_unknown_node_is_rejected(repo: Path):
    prepare(repo)
    r = spawn(repo, "domains/ghost")
    assert r.returncode == 1
    assert "不在" in r.stderr


def test_unconfirmed_tree_is_rejected(repo: Path):
    prepare(repo, status="待确认")
    r = spawn(repo, "kernel")
    assert r.returncode == 1
    assert "已确认" in r.stderr


def test_parent_and_child_branches_coexist(repo: Path):
    prepare(repo)
    assert spawn(repo, "domains/billing").returncode == 0
    r = spawn(repo, "domains/billing/invoices")
    assert r.returncode == 0, r.stderr
    branches = git(repo, "branch", "--list").stdout
    assert "feat/domains-billing-invoices" in branches
