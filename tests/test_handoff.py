"""devkit handoff：交接检查。"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

from conftest import RUNTIME, git

TEMPLATE_HANDOFF = "# demo 交接\n\n## 已完成的验收项\n- [ ] \n\n## 回退方式\n指回：{{上一个 tag}}\n"
DONE_HANDOFF = (
    "# demo 交接\n\n## 已完成的验收项\n- [x] 验收 1\n\n"
    "## 如何复现与验证\n运行 devkit test -- modules/demo，期望通过\n\n"
    "## 回退方式\n把 release.lock 指回 demo/v0.0.1\n"
)


def devkit(root: Path, *args: str, node: str = "demo"):
    return subprocess.run(
        [sys.executable, "-m", "devkit", "handoff", node, "--root", str(root), *args],
        text=True,
        capture_output=True,
    )


def make_node(repo: Path, test_body: str = "def test_ok():\n    assert True\n") -> None:
    d = repo / "modules" / "demo"
    (d / "tests").mkdir(parents=True)
    (d / "HANDOFF.md").write_text(TEMPLATE_HANDOFF, encoding="utf-8")
    (d / "CHANGELOG.md").write_text("# demo 变更记录\n", encoding="utf-8")
    (d / "tests" / "test_demo.py").write_text(test_body, encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "feat: demo node")
    git(repo, "checkout", "-q", "-b", "work")


def finish(repo: Path) -> None:
    d = repo / "modules" / "demo"
    (d / "HANDOFF.md").write_text(DONE_HANDOFF, encoding="utf-8")
    (d / "CHANGELOG.md").write_text("# demo 变更记录\n\n## [0.1.0]\n- 新增 demo\n", encoding="utf-8")


def test_placeholder_blocks_handoff(repo: Path):
    make_node(repo)
    r = devkit(repo)
    assert r.returncode == 1
    assert "占位符" in r.stderr
    assert "CHANGELOG" in r.stderr
    assert len((r.stdout + r.stderr).splitlines()) <= 10


def test_complete_handoff_passes(repo: Path):
    make_node(repo)
    finish(repo)
    r = devkit(repo)
    assert r.returncode == 0, r.stderr
    assert "可评审" in r.stdout


def test_failing_tests_block_handoff(repo: Path):
    make_node(repo, "def test_bad():\n    assert False\n")
    finish(repo)
    r = devkit(repo)
    assert r.returncode == 1
    assert "测试没有通过" in r.stderr


def test_modules_prefix_accepted(repo: Path):
    make_node(repo)
    finish(repo)
    for node in ("modules/demo", "modules/demo/"):
        r = devkit(repo, node=node)
        assert r.returncode == 0, r.stderr


def test_script_runs_standalone(repo: Path):
    make_node(repo)
    finish(repo)
    script = repo / "toolkit" / "scripts" / "handoff_check.py"
    shutil.copy2(RUNTIME / "handoff_check.py", script)
    r = subprocess.run([sys.executable, str(script), "modules/demo"], cwd=repo, text=True, capture_output=True)
    assert r.returncode == 0, r.stderr
    assert "可评审" in r.stdout
