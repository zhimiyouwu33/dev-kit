"""测试摘要脚本 run_tests.py（F5）：输出有上限、能定位失败、退出码透传。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from conftest import REPO

SCRIPT = REPO / "src" / "devkit" / "runtime" / "run_tests.py"

FAILING = """
def test_ok():
    assert 1 == 1

def test_bad():
    assert 1 + 1 == 3

@pytest.mark.parametrize("n", range(8))
def test_many(n):
    assert n < 0
"""


def make_suite(tmp_path: Path, body: str) -> Path:
    root = tmp_path / "suite"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_sample.py").write_text("import pytest\n" + body, encoding="utf-8")
    return root


def digest(root: Path, *args: str) -> subprocess.CompletedProcess:
    cmd = f"{sys.executable} -m pytest -p no:cacheprovider --junitxml=junit.xml"
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), "--cmd", cmd, "--junit", "junit.xml", *args],
        text=True,
        capture_output=True,
    )


def test_failures_are_summarised_within_limit(tmp_path: Path):
    r = digest(make_suite(tmp_path, FAILING))
    lines = r.stdout.strip().splitlines()
    assert r.returncode == 1
    assert len(lines) <= 20, r.stdout
    assert lines[0].startswith("测试：失败（通过 1，失败 9")
    assert "test_bad" in r.stdout and "tests/test_sample.py:" in r.stdout
    assert "还有 4 条" in r.stdout


def test_full_log_is_written_to_file(tmp_path: Path):
    r = digest(make_suite(tmp_path, FAILING))
    log = Path(r.stdout.split("完整日志：")[1].splitlines()[0])
    assert log.exists() and "assert 1 + 1 == 3" in log.read_text(encoding="utf-8")


def test_passing_suite(tmp_path: Path):
    r = digest(make_suite(tmp_path, "def test_ok():\n    assert True\n"))
    assert r.returncode == 0
    assert r.stdout.startswith("测试：通过（通过 1，失败 0")


def test_args_after_double_dash_reach_the_runner(tmp_path: Path):
    r = digest(make_suite(tmp_path, FAILING), "--", "-k", "test_ok")
    assert r.returncode == 0, r.stdout


@pytest.mark.parametrize("cmd", ["definitely-not-a-command-xyz", f"{sys.executable} -c 'import sys; sys.exit(3)'"])
def test_unparsable_run_reports_tail_and_exit_code(tmp_path: Path, cmd: str):
    root = make_suite(tmp_path, "")
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), "--cmd", cmd, "--junit", "junit.xml"],
        text=True,
        capture_output=True,
    )
    assert r.returncode != 0
    assert r.stdout.startswith("测试：无法解析结果")
