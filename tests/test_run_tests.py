"""测试摘要脚本 run_tests.py（F5）：输出有上限、能定位失败、退出码透传。"""

from __future__ import annotations

import importlib.util
import os
import shlex
import shutil
import subprocess
import sys
import zipapp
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
        check=False,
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
        check=False,
    )
    assert r.returncode != 0
    assert r.stdout.startswith("测试：无法解析结果")


def test_default_pytest_without_tests_is_a_pass(tmp_path: Path):
    root = tmp_path / "empty"
    root.mkdir()
    r = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], text=True, capture_output=True, check=False)
    assert r.returncode == 0
    assert r.stdout.startswith("测试：无需执行（没有测试）")


def test_explicit_cmd_exit_5_is_not_rewritten(tmp_path: Path):
    root = make_suite(tmp_path, "")
    cmd = f"{sys.executable} -c 'import sys; sys.exit(5)'"
    r = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), "--cmd", cmd, "--junit", "junit.xml"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert r.returncode == 5


def _default_cmd():
    from devkit.runtime import pytest_policy

    return pytest_policy, pytest_policy.default_cmd


def test_default_cmd_selection(tmp_path: Path, monkeypatch):
    mod, default_cmd = _default_cmd()
    policy = str(SCRIPT.with_name("pytest_policy.py"))
    monkeypatch.setattr(mod.shutil, "which", lambda _: "/bin/uv")
    assert default_cmd(tmp_path) == [sys.executable, policy]  # 没有 pyproject.toml
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    assert default_cmd(tmp_path) == ["/bin/uv", "run", "--frozen", "python", policy]
    monkeypatch.setattr(mod.shutil, "which", lambda _: None)
    assert default_cmd(tmp_path) == [sys.executable, policy]  # 找不到 uv
    py = tmp_path / ".venv/bin/python"
    py.parent.mkdir(parents=True)
    py.write_text("", encoding="utf-8")
    monkeypatch.setattr(mod.shutil, "which", lambda _: "/bin/uv")
    assert default_cmd(tmp_path) == [str(py), policy]  # .venv 优先


def default_digest(root: Path, *args: str, addopts: str = "") -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTEST_ADDOPTS": addopts}
    return subprocess.run(
        [sys.executable, "-m", "devkit", "test", "--root", str(root), "--", *args],
        cwd=root,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


@pytest.mark.parametrize(
    "args",
    [("-k", "missing"), ("-m", "missing"), ("empty",), ("empty", "--ignore=tests")],
)
def test_explicit_empty_selection_is_not_success(tmp_path: Path, args: tuple[str, ...]):
    root = make_suite(tmp_path, "def test_real(): pass\n")
    (root / "empty").mkdir()
    result = default_digest(root, *args)
    assert result.returncode == 5
    assert "选择未命中" in result.stdout
    assert "通过（" not in result.stdout
    assert Path(result.stdout.split("JUnit：")[1].strip()).is_file()


@pytest.mark.parametrize("args", [("missing.py",), ("tests/test_sample.py::test_missing",)])
def test_invalid_explicit_selection_preserves_pytest_usage_error(tmp_path: Path, args: tuple[str, ...]):
    result = default_digest(make_suite(tmp_path, ""), *args)
    assert result.returncode == 4
    assert "没有测试" not in result.stdout


def test_default_python_selection_reports_pass_exclusion_and_true_skip(tmp_path: Path):
    root = make_suite(tmp_path, "def test_real(): pass\n")
    result = default_digest(root)
    assert result.returncode == 0 and "通过 1" in result.stdout
    result = default_digest(root, "--ignore=tests")
    assert result.returncode == 0 and "没有测试" in result.stdout
    assert "JUnit：" in result.stdout
    (root / "tests/test_sample.py").write_text("import pytest\n@pytest.mark.skip\ndef test_skip(): pass\n")
    result = default_digest(root, "-k", "skip")
    assert result.returncode == 0
    assert "全部跳过" in result.stdout and "跳过 1" in result.stdout


def test_pytest_reads_effective_selection_from_env_and_ini(tmp_path: Path):
    root = make_suite(tmp_path, "def test_real(): pass\n")
    assert default_digest(root, addopts="-kmissing").returncode == 5
    (root / "pytest.ini").write_text("[pytest]\naddopts = -m missing\n")
    assert default_digest(root).returncode == 5


@pytest.mark.skipif(importlib.util.find_spec("testmon") is None, reason="需要实际 pytest-testmon")
@pytest.mark.parametrize("source", ["argv", "env", "ini"])
def test_testmon_requires_explicit_scope_without_impact_selection(tmp_path: Path, source: str):
    root = make_suite(tmp_path, "def test_real(): pass\n")
    if source == "ini":
        (root / "pytest.ini").write_text("[pytest]\naddopts = --testmon\n")
    args = ["--testmon"] if source == "argv" else []
    addopts = "--testmon" if source == "env" else ""
    result = default_digest(root, *args, "tests", addopts=addopts)
    assert result.returncode == 4 and "testmon" in result.stdout
    result = default_digest(root, *args, "--testmon-noselect", addopts=addopts)
    assert result.returncode == 4 and "testmon" in result.stdout
    result = default_digest(root, *args, "tests", "--testmon-noselect", addopts=addopts)
    assert result.returncode == 0 and "通过 1" in result.stdout
    result = default_digest(root, *args, "tests", "--testmon-noselect", "-kmissing", addopts=addopts)
    assert result.returncode == 5 and "选择未命中" in result.stdout
    result = default_digest(root, *args, "tests", "--no-testmon", addopts=addopts)
    assert result.returncode == 0 and "通过 1" in result.stdout


def test_zipapp_runs_pytest_with_the_projects_interpreter(tmp_path: Path):
    root = make_suite(tmp_path, "def test_real(): pass\n")
    launcher = root / ".venv/bin/python"
    launcher.parent.mkdir(parents=True)
    launcher.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n')
    launcher.chmod(0o755)
    package = tmp_path / "archive-source"
    shutil.copytree(REPO / "src", package, ignore=shutil.ignore_patterns("__pycache__"))
    (package / "__main__.py").write_text("from devkit.cli import main\nraise SystemExit(main())\n")
    archive = tmp_path / "devkit.pyz"
    zipapp.create_archive(package, archive)
    cli = [sys.executable, "-I", "-S", str(archive), "test", "--root", str(root)]
    result = subprocess.run(cli, text=True, capture_output=True, check=False)
    assert result.returncode == 0 and "通过 1" in result.stdout, result.stdout + result.stderr
    result = subprocess.run([*cli, "--", "-kmissing"], text=True, capture_output=True, check=False)
    assert result.returncode == 5 and "选择未命中" in result.stdout, result.stdout + result.stderr


def test_named_cases_require_the_actual_item(tmp_path: Path, monkeypatch):
    from devkit.runtime.run_tests import named_cases

    root = make_suite(tmp_path, "def test_same(): pass\n")
    (root / "tests/test_other.py").write_text("def test_same(): pass\n")
    monkeypatch.setenv("PYTEST_ADDOPTS", "tests/test_other.py")
    actual = "tests/test_sample.py::test_same"
    (report,) = named_cases(root, [actual])
    assert report["nodeid"] == actual and report["counts"]["passed"] == 1
    (root / "tests/test_sample.py").write_text("def test_different(): pass\n")
    with pytest.raises(ValueError, match="独审指定用例未实际通过"):
        named_cases(root, [actual])
