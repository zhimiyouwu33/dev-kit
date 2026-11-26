"""run_tests.py 的 Node 分支与 langinfo（ADR 0020）。"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import REPO

RUNTIME = REPO / "src" / "devkit" / "runtime"
SCRIPT = RUNTIME / "run_tests.py"
sys.path.insert(0, str(RUNTIME))

import langinfo  # noqa: E402
import run_tests  # noqa: E402


def _node_major() -> int:
    node = shutil.which("node")
    if not node:
        return 0
    out = subprocess.run([node, "--version"], text=True, capture_output=True).stdout
    m = re.match(r"v(\d+)", out)
    return int(m.group(1)) if m else 0


needs_node = pytest.mark.skipif(_node_major() < 24, reason="需要 node 24 及以上（node:test 的 JUnit 报告器）")

PASS = "import { test } from 'node:test';\ntest('ok', () => {});\n"
FAIL = "import { test } from 'node:test';\ntest('bad', () => { throw new Error('boom'); });\n"


def write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def node_project(tmp_path: Path) -> Path:
    root = tmp_path / "np"
    write(root, "package.json", json.dumps({"name": "np", "workspaces": ["modules/a", "modules/a/sub"]}))
    write(root, "modules/a/package.json", "{}")
    write(root, "modules/a/x.test.ts", PASS)
    write(root, "modules/a/sub/y.test.ts", PASS)
    write(root, "modules/a/node_modules/z.test.js", FAIL)
    write(root, "modules/_node-template/t.test.ts", FAIL)
    return root


def digest(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), *args], text=True, capture_output=True)


def test_lang_from_manifest_and_files(tmp_path: Path):
    root = node_project(tmp_path)
    assert langinfo.project_lang(root) == "node"
    write(root, "pyproject.toml", "")
    assert langinfo.project_lang(root) == "python"
    write(root, ".devkit/manifest.json", json.dumps({"options": {"lang": "node"}}))
    assert langinfo.project_lang(root) == "node"
    assert langinfo.project_lang(tmp_path) is None


def test_test_files_skip_hidden_dirs_and_dedupe(tmp_path: Path):
    root = node_project(tmp_path)
    files = langinfo.node_test_files(root, langinfo.node_workspaces(root))
    assert files == ["modules/a/sub/y.test.ts", "modules/a/x.test.ts"]


@needs_node
def test_default_runs_workspaces_only_without_duplicates(tmp_path: Path):
    r = digest(node_project(tmp_path))
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.startswith("测试：通过（通过 2，失败 0")


@needs_node
def test_main_merge_excludes_only_pending_acceptance(tmp_path: Path):
    root = node_project(tmp_path)
    write(root, "modules/integration/pending.test.ts", FAIL)
    write(root, "modules/integration-client/client.test.ts", PASS)
    workspaces = ["modules/a", "modules/integration", "modules/integration-client"]
    write(root, "package.json", json.dumps({"workspaces": workspaces}))
    r = digest(root, "--", "--ignore=modules/integration")
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.startswith("测试：通过（通过 3，失败 0")
    r = digest(root)
    assert r.returncode == 1 and "pending.test.ts" in r.stdout


@needs_node
def test_directory_argument_selects_one_node(tmp_path: Path):
    r = digest(node_project(tmp_path), "--", "modules/a/sub")
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.startswith("测试：通过（通过 1，失败 0")


@needs_node
def test_failure_reports_count_and_location(tmp_path: Path):
    root = node_project(tmp_path)
    write(root, "modules/a/bad.test.ts", FAIL)
    r = digest(root)
    assert r.returncode == 1
    assert r.stdout.startswith("测试：失败（通过 2，失败 1")
    assert "bad" in r.stdout and "modules/a/bad.test.ts" in r.stdout


def test_no_test_files_passes(tmp_path: Path):
    root = tmp_path / "empty"
    write(root, "package.json", json.dumps({"workspaces": ["modules/a"]}))
    r = digest(root)
    assert r.returncode == 0
    assert "没有测试" in r.stdout


NODE_XML = """<?xml version="1.0" encoding="utf-8"?>
<testsuites>
\t<testcase name="ok" time="0.5" classname="test" file="/p/a.test.ts"/>
\t<testcase name="bad" time="0.25" classname="test" file="/p/a.test.ts" failure="boom">
\t\t<failure type="testCodeFailure" message="boom">stack</failure>
\t</testcase>
\t<testcase name="skip" time="0" classname="test" file="/p/a.test.ts"><skipped type="skipped"/></testcase>
</testsuites>
"""


def test_parse_junit_node_without_testsuite(tmp_path: Path):
    f = tmp_path / "j.xml"
    f.write_text(NODE_XML, encoding="utf-8")
    res = run_tests.parse_junit(f, Path("/p"))
    assert (res["tests"], res["passed"], res["failures"], res["skipped"]) == (3, 1, 1, 1)
    assert res["failed"] == [("test::bad", "failure", "boom", "a.test.ts")]
    assert res["time"] == pytest.approx(0.75)
