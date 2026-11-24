from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from workflowkit import cli, demo, project
from workflowkit.common import WorkflowError, read_json


class CliDemoTests(unittest.TestCase):
    def test_binding_options_after_name_are_not_part_of_command(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "project"
            project.init_project(root, "cli", "CLI")
            with redirect_stdout(io.StringIO()):
                code = cli.main(["--root", str(root), "bind-check", "unit", "--optional", "--timeout", "4",
                                 "--", "{python}", "-c", "print('ok')"])
            self.assertEqual(code, 0)
            binding = read_json(root / ".workflow/project.json")
            self.assertEqual(binding["checks"]["unit"]["argv"], ["{python}", "-c", "print('ok')"])
            self.assertEqual(binding["checks"]["unit"]["timeout_seconds"], 4)
            self.assertNotIn("unit", binding["required_checks"])

    def test_bind_requires_explicit_command_separator(self):
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as raised:
                cli.main(["bind-check", "unit"])
        self.assertEqual(raised.exception.code, 2)

    def test_actual_demo_preserves_originals_and_blocks_wrong_version(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "demo"
            result = demo.run_demo(output)
            self.assertTrue(result["ok"])
            self.assertTrue(result["bad_release_blocked"])
            report = json.loads((output / "report.json").read_text())
            self.assertTrue(report["good_candidate"]["ok"])
            self.assertFalse(report["bad_candidate"]["ok"])
            self.assertEqual(report["bad_unit_status"], "PASS")
            self.assertEqual(report["bad_journey_status"], "FAIL")
            self.assertTrue(report["rollback_old_artifact_reads_original"])
            self.assertTrue(report["legacy_cli_original_preserved"])
            with self.assertRaises(WorkflowError):
                demo.run_demo(output)

    def test_demo_checks_each_semantic_link_not_only_count(self):
        broken = demo.RENDER.replace("/audit/{version}", "/raw/{version}").replace("/batch/{version}", "/raw/{version}")
        with tempfile.TemporaryDirectory() as temporary, patch.object(demo, "RENDER", broken):
            with self.assertRaises(WorkflowError) as raised:
                demo.run_demo(Path(temporary) / "demo")
            self.assertIn("正确候选未通过", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
