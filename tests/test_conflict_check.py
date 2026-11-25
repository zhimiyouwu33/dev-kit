import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "src" / "devkit" / "runtime" / "conflict_check.py"


@pytest.fixture
def repo(tmp_path):
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    return tmp_path


def _check(repo, name, text):
    (repo / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    return subprocess.run([sys.executable, str(SCRIPT)], cwd=repo, text=True, capture_output=True)


@pytest.mark.parametrize("name", ["a.md.new", "docs/b.md.merge"])
def test_leftover_files_blocked(repo, name):
    (repo / name).parent.mkdir(exist_ok=True)
    r = _check(repo, name, "x\n")
    assert r.returncode == 1 and name in r.stderr


@pytest.mark.parametrize(
    "text",
    ["a\n<<<<<<< 当前\nb\n", "a\n>>>>>>> 新版\n", "a\n=======\nb\n"],
)
def test_conflict_markers_blocked(repo, text):
    r = _check(repo, "a.md", text)
    assert r.returncode == 1 and "a.md" in r.stderr


def test_normal_file_passes(repo):
    r = _check(repo, "a.md", "普通内容\n  ======= 缩进的不算\n")
    assert r.returncode == 0, r.stderr
