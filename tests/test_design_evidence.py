"""Receipts bind actual review evidence and candidate-only behavior to Git objects."""

import sys
import tomllib
from pathlib import Path

import pytest
from brownfield_fixture import commit, git, put
from design_pilot import OVERVIEW, REVIEW, Pilot

from devkit.runtime import design_gate


def test_design_evidence_and_deferred_scenarios(tmp_path):
    pilot = Pilot(tmp_path / "pilot", "new", [sys.executable, "-B", "-m", "devkit"])
    pilot.setup()
    pilot.draft()
    root = pilot.root
    case = "modules/integration/tests/receipt_cases.py"
    put(root, case, "def test_future_receipt():\n    assert False, 'feature is pending'\n")
    layout = root / design_gate.LAYOUT
    layout.write_text(layout.read_text() + f'candidate_tests=["{case}"]\n')
    spec = root / OVERVIEW
    original = spec.read_text()
    spec.write_text(original + "\n[验收决策](missing.md)\n")
    rev = commit(root, "docs: point to a missing design source")
    with pytest.raises(ValueError, match="设计引用缺失"):
        design_gate.snapshot(root, rev)
    spec.write_text(original + "\n[决定](decision.md)\n")
    put(root, "docs/architecture/decision.md", "# 验收决定\n批准延迟执行的公开行为测试。\n")
    review_note = "docs/architecture/design-findings.md"
    put(root, review_note, "# 独立审核\n复核拒绝后数据库写入与旧入口语义。\n")
    with (root / "docs/INDEX.md").open("a") as stream:
        for name in ("docs/architecture/decision.md", review_note):
            stream.write(f"| {name} | 审核依据 | 设计时 | 有效 | 2026-11-26 |\n")
    revision = commit(root, "docs: bind independent acceptance inputs")
    _, frozen, before = design_gate.snapshot(root, revision)
    assert case in frozen and "docs/architecture/decision.md" in frozen
    pilot.synthetic_review()
    review = root / REVIEW
    review.write_text(review.read_text().replace(OVERVIEW, review_note))
    revision = commit(root, "docs: bind the written review")
    pilot.approve("isolated test owner")
    design_gate.require_ready(root, revision)
    with pytest.raises(ValueError, match="未通过"):
        design_gate.run_scopes(root, [case])
    put(root, review_note, "# 独立审核\n审查报告发生改变。\n")
    drift = commit(root, "docs: revise review after approval")
    with pytest.raises(ValueError, match="审核已变化"):
        design_gate.require(root, drift)
    git(root, "switch", "--detach", revision)
    put(root, case, "def test_future_receipt():\n    assert True\n")
    changed = commit(root, "test: change candidate behavior after approval")
    assert design_gate.snapshot(root, changed)[2] != before
    with pytest.raises(ValueError, match="过期"):
        design_gate.require(root, changed)


def test_scoped_counts_use_project_root_under_outer_pytest_config(tmp_path):
    from devkit.runtime import run_tests

    put(tmp_path, "pytest.ini", "[pytest]\n")
    root = tmp_path / "nested"
    put(root, "checks/test_boundary.py", "def test_scoped():\n    assert True\n")
    result = run_tests.run(root, ["checks/test_boundary.py"], case_scope="checks/test_boundary.py")
    assert result.code == 0 and result.counts["passed"] == 1


def test_installed_manual_includes_runnable_review_fields():
    root = Path(__file__).resolve().parents[1]
    manual = Path("docs/manual/how-to.md")
    heading = "## 从总蓝图到联合候选"
    source = (root / manual).read_text().split(heading)[1].split("\n## ")[0]
    installed = (root / "src/devkit/templates/project" / manual).read_text()
    assert installed.split(heading)[1].split("\n## ")[0] == source
    blocks = [block.split("```")[0] for block in source.split("```toml\n")[1:]]
    review = next(record for block in blocks if "reviewer" in (record := tomllib.loads(block)))
    assert review["evidence"] and review["evidence_files"]
    assert review["fingerprint"] and review["specification"] == review["engineering"] == "pass"
