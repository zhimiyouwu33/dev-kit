"""共同验收用例的发现范围、计数与发布门禁。"""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import REPO, git
from test_lang_node import MAJOR
from test_release_rollback import commit, run, tags, write
from test_release_rollback import project as release_project

from devkit.core.vendor import vendor
from devkit.runtime import git_assist_lib as lib
from devkit.runtime.git_assist_merge import merge_branch

project = release_project


@pytest.mark.parametrize("case", ["missing", "empty", "skip", "fail"])
def test_release_requires_executed_integration_cases(project: Path, case: str, capsys):
    suite = project / "modules/integration/tests/checke2e.py"
    suite.unlink()
    if case == "empty":
        suite.write_text("# no cases\n")
    elif case == "skip":
        suite.write_text("import pytest\n@pytest.mark.skip\ndef test_e2e(): pass\n")
    elif case == "fail":
        suite.write_text("def test_e2e(): assert False\n")
    else:
        suite.parent.rmdir()
    commit(project, "test: change shared suite")
    assert run(project, "release", "0.1.0", "--yes") == 1
    captured = capsys.readouterr()
    assert "verified_by:" not in captured.out and "modules/integration/tests" in captured.err
    assert not tags(project) and not (project / "release.lock").exists()


def test_pytest_addopts_outside_shared_suite_cannot_satisfy_release(project: Path, capsys):
    write(project, "pytest.ini", "[pytest]\npython_files = check*.py\naddopts = modules/domains/todo/tests\n")
    write(project, "modules/integration/tests/checke2e.py", "# empty\n")
    commit(project, "test: collect extra passing unit by default")
    assert run(project, "release", "0.1.0", "--yes") == 1
    assert "共同验收测试未通过" in capsys.readouterr().err
    assert not (project / "release.lock").exists() and not tags(project)


@pytest.mark.skipif(MAJOR is None or MAJOR < 24, reason="需要 Node 24 及以上")
def test_shared_node_cases_drive_default_tests_and_release(project: Path, capsys):
    write(project, "package.json", '{"workspaces": ["modules/domains/todo"]}')
    write(project, "modules/domains/todo/tests/unit.test.mjs", "import {test} from 'node:test'; test('ok',()=>{});")
    shared = "modules/integration/tests/shared.test.mjs"
    write(project, shared, "import {test} from 'node:test'; test('bad',()=>{throw Error('bad')});")
    commit(project, "test: fail shared case outside workspaces")
    from devkit.runtime import run_tests

    assert run_tests.main(["--root", str(project)]) == 1
    assert run(project, "release", "0.1.0") == 1
    assert "verified_by:" not in capsys.readouterr().out
    for text in ["", "test.skip('later',()=>{})", "describe('empty',()=>{})"]:
        write(project, shared, f"import {{test,describe}} from 'node:test'; {text}")
        commit(project, "test: absent shared coverage")
        assert run(project, "release", "0.1.0", "--yes") == 1
        assert not tags(project) and "verified_by:" not in capsys.readouterr().out
    write(project, shared, "import {test} from 'node:test'; test('ok',()=>{}); test.skip('future',()=>{});")
    commit(project, "test: exercise shared behavior")
    assert run(project, "release", "0.1.0") == 1
    assert f"modules/integration/tests @ {lib.head(project)} (passed=1, skipped=1)" in capsys.readouterr().out


def test_merge_keeps_original_tip_on_empty_scope_then_accepts_exclusion_only(project: Path):
    vendor(project)
    shared = "modules/integration/tests/checke2e.py"
    for target in ("modules/domains/todo/tests/checktodo.py", "modules/shells/cli/tests/checkcli.py"):
        (project / target).unlink()
    commit(project, "chore: install runtime with only shared checks")
    before = lib.head(project)
    git(project, "switch", "-c", "change")
    write(project, shared, "def test_shared(): assert False\n")
    commit(project, "test: introduce a failing shared check")
    tip = lib.head(project)
    git(project, "switch", "main")
    ok, lines = merge_branch(project, "main", "change", True, ["modules/domains/todo/tests"])
    assert not ok and any("选择未命中" in line for line in lines)
    assert lib.head(project) == before and lib.is_clean(project)
    ok, lines = merge_branch(project, "main", "change", True, ["--ignore=modules/integration"])
    assert ok, lines
    assert lib.is_ancestor(tip, lib.head(project), project)


def test_release_runs_its_shared_suite_after_legitimate_empty_unit_phase(project: Path, capsys):
    shared = "modules/integration/tests/checke2e.py"
    for target in ("modules/domains/todo/tests/checktodo.py", "modules/shells/cli/tests/checkcli.py"):
        (project / target).unlink()
    write(project, shared, "def test_shared(): assert False\n")
    commit(project, "test: prove failing shared check blocks release")
    assert run(project, "release", "0.1.0", "--yes") == 1
    assert "test_shared" in capsys.readouterr().err
    assert not tags(project) and not (project / "release.lock").exists()
    write(project, shared, "def test_shared(): assert True\n")
    commit(project, "test: exercise passing shared check")
    tested = lib.head(project)
    assert run(project, "release", "0.1.0", "--yes") == 0
    lock = (project / "release.lock").read_text()
    assert f"modules/integration/tests @ {tested} (passed=1, skipped=0)" in lock


def test_cli_excludes_outside_addopts_and_distinguishes_collect_only(project: Path, monkeypatch):
    scope = "modules/domains/todo/tests"
    target = scope + "/checktodo.py"
    (project / target).unlink()
    monkeypatch.setenv("PYTEST_ADDOPTS", "modules/shells/cli/tests")
    env = {**os.environ, "PYTHONPATH": str(REPO / "src")}
    cli = [sys.executable, "-m", "devkit", "test", "--root", str(project), "--", scope]
    result = subprocess.run(cli, capture_output=True, text=True, env=env, check=False)
    assert result.returncode == 5 and "选择未命中" in result.stdout
    write(project, target, "def test_inside(): pass\n")
    result = subprocess.run([*cli, "--collect-only"], capture_output=True, text=True, env=env, check=False)
    assert result.returncode == 0 and "仅收集" in result.stdout and "通过 0" not in result.stdout
    result = subprocess.run([*cli, "-kmissing", "--collect-only"], capture_output=True, text=True, env=env, check=False)
    assert result.returncode == 5 and "选择未命中" in result.stdout


def test_scoped_merge_requires_actual_pass_across_bound_directories(project: Path, monkeypatch):
    vendor(project)
    first = "modules/domains/todo/tests"
    second = "modules/integration/tests"
    write(project, first + "/checktodo.py", "import pytest\n@pytest.mark.skip\ndef test_first(): pass\n")
    (project / second / "checke2e.py").unlink()
    outside = "modules/shells/cli/tests"
    monkeypatch.setenv("PYTEST_ADDOPTS", outside)
    assert lib.check_all(project, [first, second]) is not None
    write(project, second + "/checke2e.py", "def test_second(): pass\n")
    monkeypatch.setenv("PYTEST_ADDOPTS", f"{outside} --collect-only")
    assert lib.check_all(project, [first, second]) is not None
    monkeypatch.setenv("PYTEST_ADDOPTS", outside)
    assert lib.check_all(project, [first, second]) is None


@pytest.mark.skipif(MAJOR is None or MAJOR < 24, reason="需要 Node 24 及以上")
def test_scoped_merge_refuses_unparseable_node_junit(project: Path):
    vendor(project)
    write(project, "package.json", '{"workspaces": ["modules/domains/todo"]}')
    scope = "modules/domains/todo/tests"
    write(project, scope + "/ansi.test.mjs", "import {test} from 'node:test'; test('\\u001b[31mx', () => {});")
    assert lib.check_all(project, [scope]) is not None


@pytest.mark.parametrize("selection, expected", [("test_fn", 1), ("TestGroup", 2), ("TestGroup::test_param[1]", 1)])
def test_cli_nodeid_excludes_same_file_injected_cases(project: Path, monkeypatch, selection: str, expected: int):
    test_file = "modules/domains/todo/tests/checktodo.py"
    write(
        project,
        test_file,
        """import pytest
def test_extra(): raise AssertionError("must not run")
def test_fn(): pass
class TestGroup:
    @pytest.mark.parametrize("value", [1, 2])
    def test_param(self, value): pass
""",
    )
    env = {**os.environ, "PYTHONPATH": str(REPO / "src")}
    monkeypatch.setitem(env, "PYTEST_ADDOPTS", f"{test_file}::test_extra")
    cli = [sys.executable, "-m", "devkit", "test", "--root", str(project), "--", f"{test_file}::{selection}"]
    result = subprocess.run(cli, capture_output=True, text=True, env=env, check=False)
    assert result.returncode == 0 and f"通过 {expected}" in result.stdout, result.stdout


def test_cli_explicit_path_does_not_import_outside_addopts_file(project: Path):
    scope = "modules/domains/todo/tests"
    outside = "modules/shells/cli/tests/checkcli.py"
    write(project, outside, 'raise AssertionError("outside file was imported")\n')
    env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTEST_ADDOPTS": outside}
    cli = [sys.executable, "-m", "devkit", "test", "--root", str(project), "--", scope]
    result = subprocess.run(cli, capture_output=True, text=True, env=env, check=False)
    assert result.returncode == 0 and "通过 1" in result.stdout, result.stdout
