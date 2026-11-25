"""devkit 运行时子命令冒烟测试：python -m devkit <命令> --root <种子副本>。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from conftest import git
from test_spawn_prompt import prepare


def devkit(*args: str, cwd: Path | None = None, stdin: str | None = None):
    return subprocess.run([sys.executable, "-m", "devkit", *args], text=True, capture_output=True, cwd=cwd, input=stdin)


def test_tree_check(repo: Path):
    prepare(repo)
    r = devkit("tree", "--root", str(repo), "--check")
    assert r.returncode == 0, r.stderr
    assert "2 个节点" in r.stdout


def test_spawn_list_and_dry_run(repo: Path):
    prepare(repo)
    r = devkit("spawn", "--root", str(repo), "--list")
    assert r.returncode == 0, r.stderr
    assert "domains/todo" in r.stdout
    r = devkit("spawn", "domains/todo", "--root", str(repo), "--dry-run")
    assert r.returncode == 0, r.stderr
    assert "feat/domains-todo" in r.stdout
    assert "feat/domains-todo" not in git(repo, "branch", "--list").stdout


def test_brief(proj: Path):
    r = devkit("brief", "--root", str(proj), stdin=f'{{"cwd": "{proj}"}}')
    assert r.returncode == 0, r.stderr
    assert "SessionStart" in r.stdout


def test_test_command(proj: Path):
    r = devkit("test", "--root", str(proj), "--cmd", f"{sys.executable} -c pass", "--", "x")
    assert "测试：" in r.stdout


def test_deps(proj: Path):
    r = devkit("deps", "--root", str(proj))
    assert r.returncode == 0, r.stderr
    assert "依赖检查" in r.stdout


def test_brief_root_option_selects_project(proj, tmp_path):
    import json
    import subprocess
    import sys

    r = subprocess.run([sys.executable, "-m", "devkit", "brief", "--root", str(proj)], text=True, capture_output=True)
    assert r.returncode == 0
    assert "项目简报" in json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
    outside = subprocess.run(
        [sys.executable, "-m", "devkit", "brief", "--root", str(tmp_path)], text=True, capture_output=True
    )
    assert outside.stdout == ""
