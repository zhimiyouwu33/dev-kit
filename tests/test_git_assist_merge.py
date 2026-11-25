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
)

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


# ---------- 生成物冲突（Y13） ----------

GEN_FILE = ".claude/skills/spawn/SKILL.md"


def diverge(repo: Path, wt: Path, extra: str | None = None) -> None:
    """integ 与 feat 各改一次同一个生成物（可选再各改一个普通文件）。"""
    other = repo.parent / "other-wt"
    git(repo, "worktree", "add", "-q", str(other), INTEG)
    assert run_script(other, "gen_adapters.py").returncode == 0  # 先把生成物与其索引行放进 integ
    with (other / "docs/INDEX.md").open("a", encoding="utf-8") as f:
        f.write("| docs/agents/skills.md | 技能目录 | 查技能时 | 有效 | 2026-01-01 |\n")
    commit_all(other, "docs: generated outputs")
    for tree, side in ((other, "integ"), (wt, "feat")):
        p = tree / GEN_FILE
        p.write_text(p.read_text(encoding="utf-8") + f"手改 {side}\n", encoding="utf-8")
        if extra:
            write(tree, extra, f"x = '{side}'\n")
        commit_all(tree, f"feat(domains/billing): {side} side")
    git(repo, "worktree", "remove", str(other))


def test_integrate_regenerates_generated_conflict(ctx, capsys):
    repo, wt = ctx
    diverge(repo, wt)
    rc, cap = ga(repo, "integrate", NODE, capsys=capsys)
    assert rc == 0, cap.err
    assert "生成物冲突已重新生成" in cap.out
    assert git(repo, "merge-base", "--is-ancestor", FEAT, INTEG, check=False).returncode == 0
    shown = git(repo, "show", f"{INTEG}:{GEN_FILE}").stdout
    assert "<<<<<<<" not in shown and "手改" not in shown


def test_integrate_mixed_conflict_still_aborts(ctx, capsys):
    repo, wt = ctx
    diverge(repo, wt, extra=f"modules/{NODE}/src/a.py")
    before = rev(repo, INTEG)
    rc, cap = ga(repo, "integrate", NODE, capsys=capsys)
    assert rc == 1 and "a.py" in cap.err
    assert rev(repo, INTEG) == before
