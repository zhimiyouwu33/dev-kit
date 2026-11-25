"""git 助手：checkpoint、tag、push-plan、push、tidy。"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
from git_fixtures import (  # noqa: F401  含 pytest 夹具，需导入到本模块
    FEAT,
    INTEG,
    NODE,
    Path,
    commit_all,
    ctx,
    ga,
    git,
    git_assist,
    lines,
    pytest,
    rev,
    run_script,
    write,
)

# ---------- checkpoint ----------


def test_checkpoint_rejects_outside_changes(ctx, capsys):
    repo, wt = ctx
    write(wt, f"modules/{NODE}/src/a.py", "x = 1\n")
    write(wt, "contracts/leak.md", "x\n")
    before = rev(wt, "HEAD")
    rc, cap = ga(repo, "checkpoint", NODE, "-m", "feat(domains/billing): add a", capsys=capsys)
    assert rc == 1 and "contracts/leak.md" in cap.err
    assert rev(wt, "HEAD") == before


def test_checkpoint_rejects_bad_message(ctx, capsys):
    repo, wt = ctx
    write(wt, f"modules/{NODE}/src/a.py", "x = 1\n")
    rc, cap = ga(repo, "checkpoint", NODE, "-m", "added stuff", capsys=capsys)
    assert rc == 1 and "不合格" in cap.err


def test_checkpoint_commits_and_verifies(ctx, capsys):
    repo, wt = ctx
    write(wt, f"modules/{NODE}/src/a.py", "x = 1\n")
    before = rev(wt, "HEAD")
    msg = "feat(domains/billing): add a"
    rc, cap = ga(repo, "checkpoint", NODE, "-m", msg, capsys=capsys)
    assert rc == 0, cap.err
    assert rev(wt, "HEAD") != before
    assert git(wt, "log", "-1", "--format=%s").stdout.strip() == msg
    assert lines(cap) <= 5


def test_checkpoint_needs_checked_out_branch(ctx, capsys):
    repo, _ = ctx
    rc, cap = ga(repo, "checkpoint", "kernel", "-m", "feat: x", capsys=capsys)
    assert rc == 1 and "feat/kernel" in cap.err


# ---------- tag ----------


@pytest.mark.parametrize("name", ["domains/billing/v1.2.0", "kernel/v0.1.0", "release/v0.2.1", "skeleton/3dad864"])
def test_tag_accepts_valid_names(ctx, capsys, name):
    repo, _ = ctx
    rc, cap = ga(repo, "tag", name, "-m", "note", capsys=capsys)
    assert rc == 0, cap.err
    assert git(repo, "cat-file", "-t", name).stdout.strip() == "tag"  # 附注 tag


@pytest.mark.parametrize("name", ["v1.0.0", "domains/billing/1.2.0", "release/1.0", "skeleton/XYZ", "Domains/v1.0.0"])
def test_tag_rejects_bad_names(ctx, capsys, name):
    repo, _ = ctx
    rc, cap = ga(repo, "tag", name, capsys=capsys)
    assert rc == 1 and "不合格式" in cap.err


def test_tag_rejects_duplicate(ctx, capsys):
    repo, _ = ctx
    assert ga(repo, "tag", "release/v0.1.0")[0] == 0
    rc, cap = ga(repo, "tag", "release/v0.1.0", capsys=capsys)
    assert rc == 1 and "已存在" in cap.err


# ---------- push-plan / push ----------


@pytest.fixture
def remote(ctx, tmp_path: Path):
    repo, wt = ctx
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    git(repo, "remote", "add", "origin", str(bare))
    git(repo, "push", "-q", "origin", "main", INTEG)
    write(wt, f"modules/{NODE}/src/a.py", "x = 1\n")
    commit_all(wt, "feat(domains/billing): add a")
    assert ga(repo, "integrate", NODE, "--to-main")[0] == 0
    assert ga(repo, "tag", "release/v0.1.0")[0] == 0
    return repo, bare


def test_push_plan_is_offline(remote, capsys):
    repo, bare = remote
    git(repo, "remote", "set-url", "origin", "/nonexistent/unreachable.git")
    rc, cap = ga(repo, "push-plan", capsys=capsys)
    assert rc == 0, cap.err
    assert re.search(r"main \+\d", cap.out) and "integ/domains" in cap.out and "release/v0.1.0" in cap.out
    assert "git fetch" in cap.out and lines(cap) <= 5


def test_push_without_yes_does_not_push(remote, capsys):
    repo, bare = remote
    rc, cap = ga(repo, "push", capsys=capsys)
    assert rc == 1 and "--yes" in cap.err
    assert git(bare, "tag", "--list").stdout == ""
    assert rev(bare, "main") != rev(repo, "main")


def test_push_with_yes_pushes_plainly(remote, capsys):
    repo, bare = remote
    rc, cap = ga(repo, "push", "--yes", capsys=capsys)
    assert rc == 0, cap.err
    assert rev(bare, "main") == rev(repo, "main") and rev(bare, INTEG) == rev(repo, INTEG)
    assert git(bare, "tag", "--list").stdout.split() == ["release/v0.1.0"]
    rc, cap = ga(repo, "push-plan", capsys=capsys)
    assert "没有待推送" in cap.out, "推送后计划应为空"


def test_source_has_no_forced_push():
    src = Path(git_assist.__file__).parent
    text = "".join(p.read_text(encoding="utf-8") for p in src.glob("git_assist*.py"))
    assert not re.search(r"force|\+refs|-D\b", text)


# ---------- tidy ----------


def test_tidy_removes_merged_keeps_unmerged(ctx, capsys):
    repo, wt = ctx
    assert run_script(repo, "spawn.py", "kernel").returncode == 0
    kernel_wt = repo.parent / "proj-wt" / "kernel"
    write(wt, f"modules/{NODE}/src/a.py", "x = 1\n")
    commit_all(wt, "feat(domains/billing): add a")
    assert ga(repo, "integrate", NODE)[0] == 0
    write(kernel_wt, "modules/kernel/src/k.py", "k = 1\n")
    commit_all(kernel_wt, "feat(kernel): add k")
    rc, cap = ga(repo, "tidy", capsys=capsys)
    assert rc == 0, cap.err
    assert not wt.exists() and kernel_wt.exists()
    branches = git(repo, "branch", "--list").stdout
    assert FEAT not in branches and "feat/kernel" in branches
    assert "feat/kernel" in cap.out and "尚未并入" in cap.out


def test_tidy_keeps_dirty_worktree(ctx, capsys):
    repo, wt = ctx
    write(wt, "scratch.txt", "dirty\n")
    rc, cap = ga(repo, "tidy", capsys=capsys)
    assert rc == 0 and wt.exists() and "未提交" in cap.out
