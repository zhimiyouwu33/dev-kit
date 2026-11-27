"""沙箱步骤 4：派发节点的正常、重复、未知节点、树未确认、父子节点五种情况。"""

from __future__ import annotations

import shutil
from pathlib import Path

from conftest import git, run_script
from dispatch_fixture import approve_dispatch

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


def prepare(repo: Path, status: str = "已确认", *, nested: bool = False, tag: bool = True) -> Path:
    tree = TREE if nested else "".join(row for row in TREE.splitlines(keepends=True) if "invoices" not in row)
    (repo / "docs/architecture/tree.md").write_text(tree.format(status=status), encoding="utf-8")
    nodes = ["kernel", "domains/billing"]
    if nested:
        nodes.append("domains/billing/invoices")
    for node in nodes:
        shutil.copytree(repo / "modules/_node-template", repo / "modules" / node, dirs_exist_ok=True)
        (repo / "modules" / node / "spec/SPEC.md").write_text("# SPEC\n\n## 依赖\n无\n")
    if nested:
        with (repo / "modules/domains/billing/INDEX.md").open("a", encoding="utf-8") as stream:
            stream.write("\n| invoices/INDEX.md | 子节点 | 拆分后 | 有效 | 2026-11-26 |\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "docs: add split tree")
    if tag:
        git(repo, "tag", "-a", "skeleton/test", "-m", "skeleton")
    return repo


def spawn(repo: Path, *args: str):
    return run_script(repo, "spawn.py", *args)


def test_spawn_creates_branch_and_worktree(repo: Path):
    prepare(repo)
    approve_dispatch(repo)
    r = spawn(repo, "domains/billing")
    assert r.returncode == 0, r.stderr
    branches = git(repo, "branch", "--list").stdout
    assert "feat/domains-billing" in branches and "integ/domains" in branches
    assert (repo.parent / "proj-wt" / "domains-billing" / "AGENTS.md").exists()
    assert git(repo, "status", "--porcelain").stdout == "", "派发后主工作区应保持干净"


def test_repeat_spawn_is_rejected(repo: Path):
    prepare(repo)
    approve_dispatch(repo)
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
    for args in ((), ("--force",)):
        r = spawn(repo, "kernel", *args)
        assert r.returncode == 1 and "已确认" in r.stderr
    assert not (repo.parent / "proj-wt").exists()


def test_only_the_leaf_can_get_a_worktree(repo: Path):
    prepare(repo, nested=True)
    baseline = approve_dispatch(repo)
    for args in ((), ("--force",)):
        rejected = spawn(repo, "domains/billing", *args)
        assert rejected.returncode == 1 and "叶节点" in rejected.stderr
    assert not (repo.parent / "proj-wt").exists()
    assert not git(repo, "branch", "--list", "feat/*", "integ/*").stdout
    r = spawn(repo, "domains/billing/invoices")
    assert r.returncode == 0, r.stderr
    assert git(repo, "rev-parse", "feat/domains-billing-invoices").stdout.strip() == baseline
    assert not git(repo, "branch", "--list", "feat/domains-billing").stdout


def test_spawn_with_stale_integration_requires_intentional_base(repo: Path):
    prepare(repo, nested=True)
    old = approve_dispatch(repo)
    git(repo, "branch", "integ/domains", old)
    # main 的节点和集成分支上的节点不同。
    node = repo / "modules/domains/billing/invoices/spec/SPEC.md"
    node.write_text("changed on main")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "docs: update child")
    r = spawn(repo, "domains/billing/invoices")
    assert r.returncode == 1 and old in r.stderr and "--base" in r.stderr
    assert git(repo, "rev-parse", "integ/domains").stdout.strip() == old
    assert not git(repo, "branch", "--list", "feat/domains-billing-invoices").stdout.strip()
    assert not (repo.parent / "proj-wt").exists()
    r = spawn(repo, "domains/billing/invoices", "--base", old)
    assert r.returncode == 0 and old in r.stdout
    assert "父节点约束见 modules/domains/billing/spec/SPEC.md" in r.stdout
    assert git(repo, "rev-parse", "feat/domains-billing-invoices").stdout.strip() == old


def test_spawn_rejects_missing_entry_before_creating_branches(repo: Path):
    prepare(repo)
    git(repo, "rm", "modules/kernel/INDEX.md")
    git(repo, "commit", "-qm", "docs: missing index")
    for args in (("--dry-run",), ("--force",), ()):
        r = spawn(repo, "kernel", *args)
        assert r.returncode == 1 and "modules/kernel/INDEX.md" in r.stderr
    assert not git(repo, "branch", "--list", "integ/kernel", "feat/kernel").stdout.strip()
    assert not (repo.parent / "proj-wt").exists()
