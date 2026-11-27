"""git 助手：integrate、sync 与生成物冲突的自动处理（Y13）。"""

from __future__ import annotations

from pathlib import Path

from git_fixtures import (  # noqa: F401  含 pytest 夹具，需导入到本模块
    FEAT,
    INTEG,
    NODE,
    Path,
    commit_all,
    ctx,
    ga,
    git,
    lines,
    rev,
    run_script,
    write,
    write_tested_module,
)

# ---------- integrate ----------


def test_integrate_into_integ_and_main(ctx, capsys):
    repo, wt = ctx
    write_tested_module(wt, "a", "x", 1)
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


def test_integrate_reverts_when_node_has_no_tests(ctx, capsys):
    repo, wt = ctx
    write(wt, f"modules/{NODE}/src/a.py", "x = 1\n")
    commit_all(wt, "feat(domains/billing): untested change")
    before = rev(repo, INTEG)
    rc, cap = ga(repo, "integrate", NODE, capsys=capsys)
    assert rc == 1 and "撤销" in cap.err
    assert rev(repo, INTEG) == before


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
    integration = repo.parent / "integration-wt"
    git(repo, "worktree", "add", "-q", str(integration), INTEG)
    write(integration, "modules/integration/tests/test_acceptance.py", "def test_later():\n    assert False\n")
    commit_all(integration, "test(integration): reserve failing acceptance")
    git(repo, "worktree", "remove", str(integration))
    write_tested_module(wt, "b", "y", 2)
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


# ---------- 生成物冲突（Y13） ----------

GEN_FILE = ".claude/skills/spawn/SKILL.md"


def diverge(repo: Path, wt: Path, extra: str | None = None) -> None:
    """Legacy generated conflict during owner synchronization, with two real Git sides."""
    generated = run_script(repo, "gen_adapters.py")
    assert generated.returncode == 0, generated.stderr
    commit_all(repo, "docs: generated outputs")
    git(wt, "merge", "--ff-only", "main")
    for tree, side in ((repo, "main"), (wt, "feat")):
        p = tree / GEN_FILE
        p.write_text(p.read_text(encoding="utf-8") + f"手改 {side}\n", encoding="utf-8")
        if extra:
            write(tree, extra, f"x = '{side}'\n")
        commit_all(tree, f"feat(domains/billing): {side} side")


def test_sync_regenerates_generated_conflict(ctx, capsys):
    repo, wt = ctx
    diverge(repo, wt)
    rc, cap = ga(repo, "sync", NODE, capsys=capsys)
    assert rc == 0, cap.err
    assert "生成物冲突已重新生成" in cap.out
    assert git(repo, "merge-base", "--is-ancestor", "main", FEAT, check=False).returncode == 0
    shown = git(repo, "show", f"{FEAT}:{GEN_FILE}").stdout
    assert "<<<<<<<" not in shown and "手改" not in shown


def test_sync_mixed_conflict_still_aborts(ctx, capsys):
    repo, wt = ctx
    diverge(repo, wt, extra=f"modules/{NODE}/src/a.py")
    before = rev(repo, FEAT)
    rc, cap = ga(repo, "sync", NODE, capsys=capsys)
    assert rc == 1 and "a.py" in cap.err
    assert rev(repo, FEAT) == before and git(wt, "status", "--porcelain").stdout == ""


def test_integrate_rejects_generated_file_written_by_node(ctx, capsys):
    repo, wt = ctx
    write(wt, GEN_FILE, "<!-- 由 toolkit/scripts/gen_adapters.py 生成 -->\n")
    commit_all(wt, "chore(domains/billing): attempt to change the shared adapter")
    before = rev(repo, INTEG)
    rc, cap = ga(repo, "integrate", NODE, capsys=capsys)
    assert rc == 1 and GEN_FILE in cap.err
    assert rev(repo, INTEG) == before
