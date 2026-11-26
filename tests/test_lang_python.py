"""Python 语言叠加层端到端：init --lang python、node add、uv sync、测试、导入、ruff（ADR 0019、0021）。"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.core import registrars
from devkit.core.lang_python import MARKER, PythonRegistrar
from devkit.core.registrars import NodeError, NodeNames

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="需要 uv")

NODES = ("kernel", "domains/todo", "domains/todo/sub")
TYPES = {"kernel": "内核", "domains/todo": "领域", "domains/todo/sub": "领域"}
ENV = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONPATH")}


def sh(root: Path, *cmd: str, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=root, text=True, capture_output=True, env=ENV, timeout=timeout)


def py(root: Path, script: str, *args: str) -> subprocess.CompletedProcess:
    return sh(root, sys.executable, f"toolkit/scripts/{script}", *args)


def sync_or_skip(root: Path) -> None:
    r = sh(root, "uv", "sync")
    if r.returncode != 0:
        pytest.skip(f"uv sync 失败（可能没有网络或缓存）：{r.stderr.strip().splitlines()[-1:]}")


def link_child(root: Path, child: str) -> None:
    parent, name = child.rsplit("/", 1)
    idx = root / "modules" / parent / "INDEX.md"
    lines = idx.read_text(encoding="utf-8").split("\n")
    last = max(i for i, ln in enumerate(lines) if ln.startswith("|"))
    lines.insert(last + 1, f"| {name}/INDEX.md | 子节点 {name} 的文档索引 | 需要了解子节点时 | 有效 | 2026-11-25 |")
    idx.write_text("\n".join(lines), encoding="utf-8")


def make_project(base: Path, nodes: tuple[str, ...]) -> Path:
    root = base / "demo-app"
    assert main(["init", str(root), "--name", "示例", "--lang", "python"]) == 0
    for n in nodes:
        rc = main(["node", "add", n, "--type", TYPES[n], "--desc", "样例", "--root", str(root)])
        if n.count("/") == 2:  # 子节点要由人把它登记进父节点索引，此前文档检查必然报 I004
            assert rc == 1
            link_child(root, n)
        else:
            assert rc == 0
    sync_or_skip(root)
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


def test_no_nodes_sync_and_run_tests_pass(empty: Path):
    assert sh(empty, "uv", "sync").returncode == 0
    r = py(empty, "run_tests.py")
    assert r.returncode == 0 and "没有测试" in r.stdout


def test_nodes_registered_in_packages(full: Path):
    text = (full / "pyproject.toml").read_text(encoding="utf-8")
    assert len(re.findall(r'^    "modules/.+/src/.+",$', text, re.M)) == 3
    assert '"modules/domains/todo/sub/src/demo_app_domains_todo_sub",' in text


def test_run_tests_counts_and_single_node(full: Path):
    r = py(full, "run_tests.py")
    assert r.returncode == 0 and "通过 3，" in r.stdout, r.stdout
    one = py(full, "run_tests.py", "--", "modules/domains/todo/sub")
    assert one.returncode == 0 and "通过 1，" in one.stdout, one.stdout


def test_nested_node_importable(full: Path):
    r = sh(full, "uv", "run", "python", "-c", "import demo_app_domains_todo, demo_app_domains_todo_sub")
    assert r.returncode == 0, r.stderr


def test_ruff_clean(full: Path):
    assert sh(full, "uv", "run", "ruff", "check", ".").returncode == 0
    assert sh(full, "uv", "run", "ruff", "format", "--check", ".").returncode == 0


def test_docs_and_deps_checks_after_nodes(full: Path):
    assert py(full, "docs_lint.py").returncode == 0
    assert py(full, "deps_check.py").returncode == 0


# 登记函数单元测试

TOML = f'[tool.hatch.build.targets.wheel]\n{MARKER}\npackages = [\n    "modules/a/src/x_a",\n]\n\n[tool.other]\n'
NAMES = NodeNames("kernel", "x_kernel", "@x/kernel")


def plan(tmp_path: Path, text: str) -> str:
    (tmp_path / "pyproject.toml").write_text(text, encoding="utf-8")
    return PythonRegistrar().plan(tmp_path, NAMES)["pyproject.toml"]


def test_plan_inserts_before_closing_bracket(tmp_path: Path):
    got = plan(tmp_path, TOML)
    assert got == TOML.replace('x_a",\n]', 'x_a",\n    "modules/kernel/src/x_kernel",\n]')


def test_plan_into_empty_list(tmp_path: Path):
    got = plan(tmp_path, f"{MARKER}\npackages = [\n]\n")
    assert got == f'{MARKER}\npackages = [\n    "modules/kernel/src/x_kernel",\n]\n'


def test_plan_rejects_duplicate_and_missing_section(tmp_path: Path):
    with pytest.raises(NodeError, match="已有"):
        plan(tmp_path, TOML.replace("modules/a/src/x_a", "modules/kernel/src/x_kernel"))
    with pytest.raises(NodeError, match="固定注释"):
        plan(tmp_path, TOML.replace(MARKER, "# 别的注释"))
    with pytest.raises(NodeError, match="packages"):
        plan(tmp_path, f"{MARKER}\n[x]\n")


def test_python_registered():
    assert isinstance(registrars.REGISTRARS["python"], PythonRegistrar)


def test_post_warns_without_uv(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda _: None)
    assert "uv sync" in PythonRegistrar().post(tmp_path)[0]
