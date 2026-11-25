"""devkit git：--root 写在动作之前或之后都可用。"""

from __future__ import annotations

from conftest import git
from test_git_assist import NODE, ctx, rev, write  # noqa: F401

from devkit.cli import main


def test_root_after_action(ctx, capsys):  # noqa: F811
    repo, wt = ctx
    write(wt, f"modules/{NODE}/src/a.py", "x = 1\n")
    before = rev(wt, "HEAD")
    code = main(["git", "checkpoint", NODE, "-m", "feat(domains/billing): add a", "--root", str(repo)])
    assert code == 0, capsys.readouterr().err
    assert rev(wt, "HEAD") != before


def test_root_before_action(ctx, capsys):  # noqa: F811
    repo, wt = ctx
    write(wt, f"modules/{NODE}/src/b.py", "x = 1\n")
    code = main(["git", "--root", str(repo), "checkpoint", NODE, "-m", "feat(domains/billing): add b"])
    assert code == 0, capsys.readouterr().err
    assert git(wt, "log", "-1", "--format=%s").stdout.strip() == "feat(domains/billing): add b"
