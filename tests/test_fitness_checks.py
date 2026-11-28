"""Fitness evidence must survive a green scaffold and detect a changed dependency at delivery."""

import hashlib
import json
import sys

import pytest
from brownfield_fixture import commit, git, put
from design_pilot import CORE, Pilot

from devkit.runtime import design_gate

CASE = "journey/fitness_cases.py"
SUITE = """from pathlib import Path
import pytest

def test_available():
    assert True

def test_required():
    if Path("receipts/unavailable").exists():
        pytest.skip("required dependency unavailable")
    assert not Path("receipts/broken").exists()
"""


@pytest.mark.parametrize("route", ["new", "existing"])
def test_required_file_rechecked_before_receipt(tmp_path, route, monkeypatch):
    pilot = Pilot(tmp_path / route, route, [sys.executable, "-B", "-m", "devkit"])
    pilot.setup()
    pilot.draft()
    root = pilot.root
    layout = root / design_gate.LAYOUT
    layout.write_text(layout.read_text() + f'fitness_tests = ["{CASE}"]\n')
    missing = commit(root, "test: name absent fitness check")
    with pytest.raises(ValueError, match="普通设计文件"):
        design_gate.snapshot(root, missing)
    put(root, CASE, SUITE)
    revision = commit(root, "test: fix required test file")
    plan, frozen, fp = design_gate.snapshot(root, revision)
    legacy_fp = hashlib.sha256(json.dumps([frozen, plan.get("source_revision")], sort_keys=True).encode()).hexdigest()
    assert legacy_fp != fp
    pilot.synthetic_review()
    pilot.approve("isolated fixture only")
    approved = git(root, "rev-parse", "HEAD")
    ready = design_gate.ready_path(root, approved)
    assert ready.exists()
    if route == "new":
        assert git(root, "tag", "--list", "skeleton/*")
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k 'not required'")
    result = pilot.run("design", "verify", "--root", root, expected=1)
    assert CASE in result.stderr and not ready.exists()
    monkeypatch.delenv("PYTEST_ADDOPTS")

    for marker in ("unavailable", "broken"):
        put(root, f"receipts/{marker}", "")
        commit(root, "test: regress required dependency")
        result = pilot.run("design", "verify", "--root", root, expected=1)
        assert CASE in result.stderr
        (root / f"receipts/{marker}").unlink()

    put(root, CASE, SUITE.replace("assert True", "assert 1 == 1"))
    drift = commit(root, "test: change approved check")
    with pytest.raises(ValueError, match="过期"):
        design_gate.require(root, drift)


def test_joint_candidate_and_release_reject_skipped_constraint(tmp_path):
    from test_design_pilot import implement

    pilot = Pilot(tmp_path / "joint", "new", [sys.executable, "-B", "-m", "devkit"])
    pilot.setup()
    pilot.draft()
    root = pilot.root
    put(root, CASE, SUITE.replace("receipts/unavailable", "receipts/record.py"))
    layout = root / design_gate.LAYOUT
    layout.write_text(layout.read_text() + f'fitness_tests = ["{CASE}"]\n')
    commit(root, "test: fix constraint before dispatch")
    pilot.synthetic_review()
    pilot.approve("isolated joint fixture")
    pilot.dispatch()
    first, second = implement(pilot)
    result = pilot.run(
        "brownfield",
        "candidate",
        pilot.work / "candidate",
        "--root",
        root,
        "--base",
        git(root, "rev-parse", "HEAD"),
        "--select",
        f"{CORE}={first}",
        "--select",
        f"shells/clients={second}",
        expected=1,
    )
    assert CASE in result.stderr
    candidate = pilot.work / "candidate"
    with pytest.raises(ValueError, match=CASE):
        design_gate.check_delivery(candidate, git(candidate, "rev-parse", "HEAD"))


def test_node_fitness_rejects_filtered_green_result(tmp_path, monkeypatch):
    from test_run_tests_node import FAIL, PASS, _node_major

    from devkit.runtime import run_tests

    if _node_major() < 24:
        pytest.skip("需要 node 24")
    put(tmp_path, "package.json", "{}")
    case = "checks/required.test.mjs"
    put(tmp_path, case, PASS + FAIL.split("\n", 1)[1])
    monkeypatch.setenv("NODE_OPTIONS", '--test-name-pattern="ok"')
    ordinary = run_tests.run(tmp_path, [case], case_scope=case)
    assert ordinary.code == 0 and ordinary.counts["passed"] == 1
    with pytest.raises(ValueError, match=case):
        design_gate.local_checks(tmp_path, {"fitness_tests": [case]})
    monkeypatch.setenv("NODE_OPTIONS", "--max-old-space-size=128")
    actual = run_tests.run(tmp_path, [case], case_scope=case, require_all=True)
    assert actual.code != 0 and actual.counts["failures"] == 1
