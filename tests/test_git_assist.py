"""git 助手：全部在 tmp_path 的临时仓库里，用 spawn 风格的 feat/integ 分支与 worktree。"""

from __future__ import annotations

import re
import shutil
import subprocess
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


# ---------- integrate ----------


def test_integrate_into_integ_and_main(ctx, capsys):
    repo, wt = ctx
    write(wt, f"modules/{NODE}/src/a.py", "x = 1\n")
    commit_all(wt, "feat(domains/billing): add a")
    rc, cap = ga(repo, "integrate", NODE, capsys=capsys)
    assert rc == 0, cap.err
    assert git(repo, "merge-base", "--is-ancestor", FEAT, INTEG, check=False).returncode == 0
    assert git(repo, "merge-base", "--is-ancestor", INTEG, "main", check=False).returncode == 1
    rc, cap = ga(repo, "integrate", NODE, "--to-main", capsys=capsys)
    assert rc == 0, cap.err
    assert git(repo, "merge-base", "--is-ancestor", INTEG, "main", check=False).returncode == 0
    assert (repo / "modules" / NODE / "src" / "a.py").exists()
    assert git(repo, "worktree", "list").stdout.count("\n") == 2, "临时 worktree 应已移除"


def test_integrate_conflict_leaves_integ_unchanged(ctx, capsys):
    repo, wt = ctx
    other = repo.parent / "other-wt"
    git(repo, "worktree", "add", "-q", str(other), INTEG)
    write(other, f"modules/{NODE}/src/a.py", "x = 'integ'\n")
    commit_all(other, "feat(domains/billing): integ side")
    git(repo, "worktree", "remove", str(other))
    write(wt, f"modules/{NODE}/src/a.py", "x = 'feat'\n")
    commit_all(wt, "feat(domains/billing): feat side")
    before = rev(repo, INTEG)
    rc, cap = ga(repo, "integrate", NODE, capsys=capsys)
    assert rc == 1 and "a.py" in cap.err
    assert rev(repo, INTEG) == before
    assert git(repo, "status", "--porcelain").stdout == ""


def test_integrate_reverts_on_test_failure(ctx, capsys):
    repo, wt = ctx
    write(wt, f"modules/{NODE}/tests/test_bad.py", "def test_bad():\n    assert False\n")
    commit_all(wt, "test(domains/billing): add failing test")
    before = rev(repo, INTEG)
    rc, cap = ga(repo, "integrate", NODE, capsys=capsys)
    assert rc == 1 and "撤销" in cap.err
    assert rev(repo, INTEG) == before
    assert lines(cap) <= 5


def test_pending_acceptance_tests_do_not_block_node_merge(ctx, capsys):
    # 全流程验收发现：派发前写好的验收测试在所有节点合入前必然失败，不能挡住节点并入集成分支
    repo, wt = ctx
    write(wt, "modules/integration/tests/test_acceptance.py", "def test_later():\n    assert False\n")
    write(wt, f"modules/{NODE}/src/b.py", "y = 2\n")
    commit_all(wt, "feat(domains/billing): add b")
    rc, cap = ga(repo, "integrate", NODE, capsys=capsys)
    assert rc == 0, cap.err


# ---------- sync ----------


def advance_main(repo: Path, rel: str, text: str) -> None:
    write(repo, rel, text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "chore: update main")


def test_sync_merges_main_into_feat(ctx, capsys):
    repo, wt = ctx
    advance_main(repo, "docs/extra.txt", "x\n")
    rc, cap = ga(repo, "sync", NODE, capsys=capsys)
    assert rc == 0, cap.err
    assert (wt / "docs" / "extra.txt").exists()
    rc, cap = ga(repo, "sync", capsys=capsys)  # 不给节点：处理所有 feat 分支
    assert rc == 0 and "已包含" in cap.out


def test_sync_conflict_aborts(ctx, capsys):
    repo, wt = ctx
    write(wt, "docs/extra.txt", "feat\n")
    commit_all(wt, "docs: feat side")
    advance_main(repo, "docs/extra.txt", "main\n")
    before = rev(wt, "HEAD")
    rc, cap = ga(repo, "sync", NODE, capsys=capsys)
    assert rc == 1 and "extra.txt" in cap.err
    assert rev(wt, "HEAD") == before and git(wt, "status", "--porcelain").stdout == ""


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
