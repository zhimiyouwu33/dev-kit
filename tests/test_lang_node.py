"""Node 语言叠加层端到端：init --lang node、node add、npm install、测试、导入、tsc、biome（ADR 0020、0021）。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.core import registrars
from devkit.core.lang_node import NodeRegistrar
from devkit.core.registrars import NodeError, NodeNames


def _node_major() -> int | None:
    exe = shutil.which("node")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--version"], text=True, capture_output=True, timeout=10).stdout
        return int(out.strip().lstrip("v").split(".")[0])
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


MAJOR = _node_major()
pytestmark = pytest.mark.skipif(
    MAJOR is None or MAJOR < 24 or shutil.which("npm") is None, reason="需要 node 24 及以上与 npm"
)

NODES = ("kernel", "domains/todo", "domains/todo/sub")
TYPES = {"kernel": "内核", "domains/todo": "领域", "domains/todo/sub": "领域"}
ENV = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONPATH")}
SLUG = "demo-app"


def sh(root: Path, *cmd: str, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=root, text=True, capture_output=True, env=ENV, timeout=timeout)


def py(root: Path, script: str, *args: str) -> subprocess.CompletedProcess:
    return sh(root, sys.executable, f"toolkit/scripts/{script}", *args)


def install_or_skip(root: Path) -> None:
    r = sh(root, "npm", "install", "--no-audit", "--no-fund", "--prefer-offline")
    if r.returncode != 0:
        pytest.skip(f"npm install 失败（可能没有网络或缓存）：{r.stderr.strip().splitlines()[-1:]}")


def make_project(base: Path, nodes: tuple[str, ...]) -> Path:
    root = base / SLUG
    assert main(["init", str(root), "--name", "示例", "--lang", "node"]) == 0
    for n in nodes:
        rc = main(["node", "add", n, "--type", TYPES[n], "--desc", "样例", "--root", str(root)])
        assert rc == 0, n
    install_or_skip(root)
    return root


@pytest.fixture(scope="module")
def full(tmp_path_factory) -> Path:
    return make_project(tmp_path_factory.mktemp("full"), NODES)


@pytest.fixture(scope="module")
def empty(tmp_path_factory) -> Path:
    return make_project(tmp_path_factory.mktemp("empty"), ())


def test_init_fills_commands_and_passes_checks(empty: Path):
    assert "{{填写}}" not in (empty / "AGENTS.md").read_text(encoding="utf-8")
    assert py(empty, "docs_lint.py").returncode == 0
    assert py(empty, "deps_check.py").returncode == 0


def test_no_nodes_run_tests_and_lint_pass(empty: Path):
    r = py(empty, "run_tests.py")
    assert r.returncode == 0 and "没有测试" in r.stdout, r.stdout
    assert sh(empty, "npm", "run", "lint").returncode == 0
    r = sh(empty, "npm", "run", "typecheck")  # 生成项目的 CI 第一次推送就会跑
    assert r.returncode == 0, r.stdout + r.stderr


def test_nodes_registered_in_workspaces(full: Path):
    ws = json.loads((full / "package.json").read_text(encoding="utf-8"))["workspaces"]
    assert ws == ["modules/kernel", "modules/domains/todo", "modules/domains/todo/sub"]


def test_run_tests_counts_and_single_node(full: Path):
    r = py(full, "run_tests.py")
    assert r.returncode == 0 and "通过 3，" in r.stdout, r.stdout
    one = py(full, "run_tests.py", "--", "modules/domains/todo/sub")
    assert one.returncode == 0 and "通过 1，" in one.stdout, one.stdout
    two = py(full, "run_tests.py", "--", "modules/domains/todo")
    assert two.returncode == 0 and "通过 2，" in two.stdout, two.stdout


def test_typecheck_lint_and_checks(full: Path):
    r = sh(full, "npm", "run", "typecheck")
    assert r.returncode == 0, r.stdout + r.stderr
    r = sh(full, "npm", "run", "lint")
    assert r.returncode == 0, r.stdout + r.stderr
    assert py(full, "docs_lint.py").returncode == 0
    assert py(full, "deps_check.py").returncode == 0


def test_cross_node_import(full: Path):
    t = full / "modules/domains/todo/tests/use_kernel.test.ts"
    t.write_text(
        f"""import assert from "node:assert/strict";
import {{ test }} from "node:test";
import {{ FakeGreeter }} from "@{SLUG}/kernel/fake";
import type {{ Greeter }} from "@{SLUG}/kernel";

test("todo uses the kernel fake", () => {{
  const g: Greeter = new FakeGreeter();
  assert.equal(g.greet("x"), "hello, x");
}});
""",
        encoding="utf-8",
    )
    try:
        r = py(full, "run_tests.py", "--", "modules/domains/todo")
        assert r.returncode == 0 and "通过 3，" in r.stdout, r.stdout
    finally:
        t.unlink()


def test_deps_check_reports_lock_drift(full: Path):
    pkg = full / "modules/kernel/package.json"
    original = pkg.read_text(encoding="utf-8")
    data = json.loads(original)
    data["dependencies"] = {"left-pad": "^1.3.0"}
    pkg.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    try:
        r = py(full, "deps_check.py")
        assert r.returncode != 0 and "D003" in r.stdout + r.stderr, r.stdout + r.stderr
    finally:
        pkg.write_text(original, encoding="utf-8")


# 登记函数单元测试

NAMES = NodeNames("kernel", "x_kernel", "@x/kernel")


def plan(tmp_path: Path, text: str) -> str:
    (tmp_path / "package.json").write_text(text, encoding="utf-8")
    return NodeRegistrar().plan(tmp_path, NAMES)["package.json"]


def test_plan_appends_workspace(tmp_path: Path):
    got = json.loads(plan(tmp_path, json.dumps({"name": "x", "workspaces": ["modules/a"]})))
    assert got["workspaces"] == ["modules/a", "modules/kernel"]
    assert plan(tmp_path, '{"workspaces": []}') == '{\n  "workspaces": [\n    "modules/kernel"\n  ]\n}\n'


def test_plan_rejects_duplicate_and_missing_workspaces(tmp_path: Path):
    with pytest.raises(NodeError, match="已有"):
        plan(tmp_path, '{"workspaces": ["modules/kernel"]}')
    with pytest.raises(NodeError, match="workspaces"):
        plan(tmp_path, '{"name": "x"}')
    with pytest.raises(NodeError, match="workspaces"):
        plan(tmp_path, '{"workspaces": {"packages": []}}')


def test_node_registered():
    assert isinstance(registrars.REGISTRARS["node"], NodeRegistrar)


def test_post_warns_without_npm(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: None)
    assert "npm install" in NodeRegistrar().post(tmp_path)[0]
