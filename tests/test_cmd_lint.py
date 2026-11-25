"""devkit lint 子命令：与种子副本里的脚本行为一致。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from conftest import run_script

REPO = Path(__file__).resolve().parents[1]


def devkit_lint(proj: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "devkit", "lint", "--root", str(proj), *args],
        cwd=REPO,
        text=True,
        capture_output=True,
    )


def break_claude(proj: Path) -> None:
    (proj / "CLAUDE.md").write_text("不对\n", encoding="utf-8")


def test_clean_returns_zero(proj: Path):
    assert devkit_lint(proj).returncode == 0


def test_violation_returns_one(proj: Path):
    break_claude(proj)
    r = devkit_lint(proj)
    assert r.returncode == 1
    assert "C001" in r.stdout


def test_hook_returns_two_with_stderr(proj: Path):
    break_claude(proj)
    r = devkit_lint(proj, "--hook")
    assert r.returncode == 2
    assert "C001" in r.stderr
    assert r.stdout == ""


def test_output_matches_script(proj: Path):
    break_claude(proj)
    for extra in ((), ("--hook",), ("--strict", "--placeholders")):
        cmd = devkit_lint(proj, *extra)
        script = run_script(proj, "docs_lint.py", *extra)
        assert (cmd.returncode, cmd.stdout, cmd.stderr) == (script.returncode, script.stdout, script.stderr)
