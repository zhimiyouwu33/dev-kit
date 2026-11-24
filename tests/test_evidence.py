from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from workflowkit import evidence, project
from workflowkit.common import WorkflowError, state_dir


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.root = self.base / "project"
        self.root.mkdir()
        project.init_project(self.root, "test", "证据测试")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.invalid")
        (self.root / "app.py").write_text("print('ready')\n", encoding="utf-8")
        self.artifact = self.base / "artifact.py"
        self.artifact.write_text("print('ready')\n", encoding="utf-8")
        self.config = self.base / "config.json"
        self.config.write_text('{"mode":"test"}\n', encoding="utf-8")
        project.bind_check(self.root, "journey", ["{python}", "{artifact}"])
        self.commit()

    def git(self, *args):
        value = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True)
        self.assertEqual(value.returncode, 0, value.stderr)
        return value.stdout.strip()

    def commit(self):
        self.git("add", ".")
        self.git("commit", "-m", "fixture")

    def freeze(self, name="c001"):
        return evidence.freeze(self.root, name, str(self.artifact), str(self.config), "cli:artifact")

    def test_real_check_review_release_and_no_overwrite(self):
        manifest = self.freeze()
        self.assertFalse(evidence.verify(self.root, "c001")["ok"])
        result = evidence.run_check(self.root, "c001", "journey")
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["candidate_sha256"], manifest["identity_sha256"])
        self.assertEqual(Path(result["evidence_path"], "output.log").read_text().strip(), "ready")
        self.assertTrue(evidence.verify(self.root, "c001")["ok"])
        with self.assertRaises(WorkflowError):
            evidence.record_release(self.root, "v0.1.0", "c001")
        evidence.accept(self.root, "c001", "test-reviewer", "fixture仅测试登记协议")
        release = evidence.record_release(self.root, "v0.1.0", "c001")
        self.assertEqual(release["deployment_status"], "NOT_DEPLOYED")
        with self.assertRaises((WorkflowError, FileExistsError)):
            evidence.record_release(self.root, "v0.1.0", "c001")
        with self.assertRaises(WorkflowError):
            self.freeze()

    def test_nonzero_command_cannot_release(self):
        project.bind_check(self.root, "journey", [sys.executable, "-c", "raise SystemExit(7)"])
        self.commit()
        self.freeze()
        result = evidence.run_check(self.root, "c001", "journey")
        self.assertEqual(result["exit_code"], 7)
        self.assertEqual(result["status"], "FAIL")
        self.assertFalse(evidence.verify(self.root, "c001")["ok"])
        with self.assertRaises(WorkflowError):
            evidence.accept(self.root, "c001", "reviewer", "not allowed")

    def test_replaced_artifact_and_config_rejected(self):
        self.freeze()
        evidence.run_check(self.root, "c001", "journey")
        self.artifact.write_text("print('different build')\n", encoding="utf-8")
        self.assertFalse(evidence.verify(self.root, "c001")["ok"])
        with self.assertRaises(WorkflowError):
            evidence.run_check(self.root, "c001", "journey")
        self.artifact.write_text("print('ready')\n", encoding="utf-8")
        self.config.write_text("{}", encoding="utf-8")
        self.assertFalse(evidence.verify(self.root, "c001")["ok"])

    def test_changed_head_invalidates_evidence(self):
        self.freeze()
        evidence.run_check(self.root, "c001", "journey")
        (self.root / "app.py").write_text("print('new')\n", encoding="utf-8")
        self.commit()
        result = evidence.verify(self.root, "c001")
        self.assertFalse(result["ok"])
        self.assertTrue(any("HEAD" in value for value in result["errors"]))

    def test_mutation_during_check_fails_even_exit_zero(self):
        command = "from pathlib import Path; Path('app.py').write_text('changed'); print('unit pass')"
        project.bind_check(self.root, "journey", [sys.executable, "-c", command])
        self.commit()
        self.freeze()
        result = evidence.run_check(self.root, "c001", "journey")
        self.assertEqual(result["exit_code"], 0)
        self.assertEqual(result["status"], "FAIL")

    def test_missing_or_modified_raw_log_rejected(self):
        self.freeze()
        run = evidence.run_check(self.root, "c001", "journey")
        log = Path(run["evidence_path"]) / "output.log"
        log.write_text("fabricated", encoding="utf-8")
        self.assertFalse(evidence.verify(self.root, "c001")["ok"])
        log.unlink()
        self.assertFalse(evidence.verify(self.root, "c001")["ok"])

    def test_new_run_requires_new_review(self):
        self.freeze()
        evidence.run_check(self.root, "c001", "journey")
        evidence.accept(self.root, "c001", "reviewer", "checked prior run")
        evidence.run_check(self.root, "c001", "journey")
        with self.assertRaises(WorkflowError):
            evidence.record_release(self.root, "v1", "c001")
        evidence.accept(self.root, "c001", "reviewer", "checked latest run")
        self.assertEqual(evidence.record_release(self.root, "v1", "c001")["version"], "v1")

    def test_empty_required_checks_cannot_freeze(self):
        path = self.root / ".workflow/project.json"
        binding = json.loads(path.read_text())
        binding["required_checks"] = []
        path.write_text(json.dumps(binding), encoding="utf-8")
        self.commit()
        with self.assertRaises(WorkflowError):
            self.freeze()

    def test_timeout_creates_failure_evidence(self):
        project.bind_check(self.root, "journey", [sys.executable, "-c", "import time; time.sleep(5)"], timeout_seconds=1)
        self.commit()
        self.freeze()
        result = evidence.run_check(self.root, "c001", "journey")
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("超时" in value for value in result["errors"]))

    def test_data_snapshot_is_bound(self):
        data = self.base / "data.json"
        data.write_text('{"version":1}', encoding="utf-8")
        evidence.freeze(self.root, "c001", str(self.artifact), str(self.config), "cli:artifact", str(data))
        evidence.run_check(self.root, "c001", "journey")
        data.write_text('{"version":2}', encoding="utf-8")
        self.assertFalse(evidence.verify(self.root, "c001")["ok"])

    def test_failed_rerun_wins_even_with_same_clock_and_invalidates_review(self):
        switch = self.base / "switch.txt"
        switch.write_text("0", encoding="utf-8")
        command = f"from pathlib import Path; raise SystemExit(int(Path({str(switch)!r}).read_text()))"
        project.bind_check(self.root, "journey", [sys.executable, "-c", command])
        self.commit()
        self.freeze()
        with patch.object(evidence, "utc_now", return_value="2026-01-01T00:00:00Z"):
            first = evidence.run_check(self.root, "c001", "journey")
            evidence.accept(self.root, "c001", "reviewer", "first pass")
            switch.write_text("7", encoding="utf-8")
            second = evidence.run_check(self.root, "c001", "journey")
        self.assertGreater(second["sequence"], first["sequence"])
        self.assertEqual(second["status"], "FAIL")
        self.assertEqual(evidence.verify(self.root, "c001")["checks"]["journey"], "FAIL")
        with self.assertRaises(WorkflowError):
            evidence.record_release(self.root, "vbad", "c001")

    def test_interrupted_attempt_cannot_fall_back_to_previous_pass(self):
        self.freeze()
        evidence.run_check(self.root, "c001", "journey")
        incomplete = state_dir(self.root) / "candidates/c001/runs/incomplete"
        incomplete.mkdir()
        (incomplete / "output.log").write_text("started but no result", encoding="utf-8")
        result = evidence.verify(self.root, "c001")
        self.assertFalse(result["ok"])
        self.assertTrue(any("不完整" in value for value in result["errors"]))

    def test_untracked_ignored_bindings_cannot_freeze(self):
        self.git("rm", "--cached", "-r", ".workflow")
        (self.root / ".gitignore").write_text(".workflow/\n", encoding="utf-8")
        self.commit()
        self.assertEqual(self.git("ls-tree", "-r", "HEAD", ".workflow"), "")
        with self.assertRaises(WorkflowError):
            self.freeze()


if __name__ == "__main__":
    unittest.main()
