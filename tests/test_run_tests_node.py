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

from devkit.runtime import langinfo, run_tests

RUNTIME = REPO / "src" / "devkit" / "runtime"
SCRIPT = RUNTIME / "run_tests.py"


def _node_major() -> int:
    node = shutil.which("node")
    if not node:
        return 0
    out = subprocess.run([node, "--version"], text=True, capture_output=True, check=False).stdout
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
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args], text=True, capture_output=True, check=False
    )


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


@needs_node
def test_explicit_empty_node_directory_and_file_are_unmatched(tmp_path: Path):
    root = node_project(tmp_path)
    (root / "modules/empty").mkdir()
    write(root, "modules/blank.test.mjs", "")
    for target in ("modules/empty", "modules/blank.test.mjs"):
        result = digest(root, "--", target)
        assert result.returncode == 5 and "选择未命中" in result.stdout


@needs_node
def test_node_does_not_fall_back_for_a_missing_path(tmp_path: Path):
    result = digest(node_project(tmp_path), "--", "missing.test.mjs")
    assert result.returncode == 1
    assert "Could not find" in result.stdout and "missing.test.mjs" in result.stdout


@needs_node
def test_node_name_patterns_distinguish_no_match_from_a_true_skip(tmp_path: Path):
    root = node_project(tmp_path)
    write(root, "modules/a/x.test.ts", PASS + "test.skip('later', () => {});\n")
    for extra in (("--test-name-pattern=missing",), ("--test-name-pattern", "modules/a/sub")):
        result = digest(root, "--", *extra)
        assert result.returncode == 5 and "选择未命中" in result.stdout
    result = digest(root, "--", "--test-name-pattern", "later")
    assert result.returncode == 0
    assert "全部跳过" in result.stdout and "跳过 1" in result.stdout
    result = digest(root, "--", "--test-name-pattern=ok")
    assert result.returncode == 0 and "通过 2" in result.stdout


@needs_node
def test_node_preserves_invalid_pattern_and_flag_errors(tmp_path: Path):
    root = node_project(tmp_path)
    (root / "modules/empty").mkdir()
    for args, code in ((("--test-name-pattern=[",), 1), (("--devkit-unknown-node-flag",), 9)):
        result = digest(root, "--", "modules/empty", *args)
        assert result.returncode == code and "选择未命中" not in result.stdout


def test_node_exclusion_only_can_remove_all_tests(tmp_path: Path):
    result = digest(node_project(tmp_path), "--", "--ignore=modules/a")
    assert result.returncode == 0 and "无需执行（没有测试）" in result.stdout


@needs_node
def test_real_node_test_may_be_named_for_its_source_file(tmp_path: Path):
    root = node_project(tmp_path)
    target = "modules/a/filename.test.mjs"
    write(root, target, "import {test} from 'node:test'; test(import.meta.filename, () => {});")
    result = digest(root, "--", target)
    assert result.returncode == 0 and "通过 1" in result.stdout, result.stdout
    assert "JUnit：" in result.stdout


@needs_node
@pytest.mark.parametrize(
    "option",
    [
        ("--title", "quality-check"),
        ("--loader", "data:text/javascript,export%20{}"),
    ],
)
def test_node_preserves_native_option_values_before_test_paths(tmp_path: Path, option: tuple[str, ...]):
    result = digest(node_project(tmp_path), "--", *option, "modules/a/x.test.ts")
    assert result.returncode == 0 and "通过 1" in result.stdout, result.stdout


@needs_node
@pytest.mark.parametrize("pattern", [("--test-name-pattern=missing",), ("--test-name-pattern", "missing")])
def test_kit_name_filters_can_follow_path(tmp_path: Path, pattern: tuple[str, ...]):
    root = node_project(tmp_path)
    result = digest(root, "--", "--title", "quality-check", "modules/a/x.test.ts", *pattern)
    assert result.returncode == 5 and "选择未命中" in result.stdout, result.stdout
    literal = "--test-name-pattern=missing"
    write(root, literal, PASS.replace("import { test } from 'node:test';", "const { test } = require('node:test');"))
    result = digest(root, "--", "--", literal)
    assert result.returncode == 0 and "通过 1" in result.stdout, result.stdout
