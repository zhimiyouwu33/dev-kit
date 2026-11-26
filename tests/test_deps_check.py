"""依赖台账检查 deps_check.py（K10）。"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import REPO

SCRIPT = REPO / "src" / "devkit" / "runtime" / "deps_check.py"

LEDGER = """# 技术选型台账

## 已选型

| 能力 | 选择 | 类型 | 版本约束 | 许可证 | 采用节点 | 决策 | 状态 | 复检日期 |
|---|---|---|---|---|---|---|---|---|
| 测试框架 | `pytest` | 库 | `>=9.2` | MIT | 根 | 0008 | 已采纳 | 2027-02-22 |
| 构建后端 | `hatchling` | 库 | | MIT | 根 | 0009 | 提议 | 2027-02-22 |
| 前端测试 | `vitest` | 库 | | MIT | web | 0010 | 已采纳 | 2027-02-22 |

## 已否决的候选

| 能力 | 候选 | 否决理由 | 日期 |
|---|---|---|---|
| 测试框架 | `nose2` | 子集 | 2026-11-24 |
"""


def project(tmp_path: Path, pyproject: str = "", package: dict | None = None) -> Path:
    root = tmp_path / "proj"
    (root / "docs").mkdir(parents=True)
    (root / "docs/tech-stack.md").write_text(LEDGER, encoding="utf-8")
    if pyproject:
        (root / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    if package is not None:
        (root / "package.json").write_text(json.dumps(package), encoding="utf-8")
    return root


def run(root: Path):
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], text=True, capture_output=True)


def test_registered_dependencies_pass(tmp_path: Path):
    r = run(
        project(tmp_path, '[dependency-groups]\ndev = ["PyTest>=9.2,<10"]\n', {"devDependencies": {"vitest": "^3"}})
    )
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize(
    "pyproject,code,name",
    [
        ('[project]\nname="x"\ndependencies = ["requests>=2"]\n', "D001", "requests"),
        ('[dependency-groups]\ndev = ["nose2"]\n', "D001", "nose2"),
        ('[build-system]\nrequires = ["hatchling"]\n', "D002", "hatchling"),
        ('[project]\nname="x"\n[project.optional-dependencies]\ncli = ["rich[jupyter]>=13"]\n', "D001", "rich"),
    ],
)
def test_python_violations(tmp_path: Path, pyproject: str, code: str, name: str):
    r = run(project(tmp_path, pyproject))
    assert r.returncode == 1
    assert f"{code} pyproject.toml: 依赖 {name} " in r.stderr


def test_node_dependency_must_be_registered(tmp_path: Path):
    r = run(project(tmp_path, package={"dependencies": {"left-pad": "1.0.0"}}))
    assert r.returncode == 1
    assert "D001 package.json: 依赖 left-pad " in r.stderr


def test_manifests_under_modules_are_checked_and_templates_skipped(tmp_path: Path):
    root = project(tmp_path)
    for node in ["domains/billing", "_node-template"]:
        (root / "modules" / node).mkdir(parents=True)
        (root / "modules" / node / "pyproject.toml").write_text(
            '[project]\nname="n"\ndependencies=["flask"]\n', encoding="utf-8"
        )
    r = run(root)
    assert "modules/domains/billing/pyproject.toml" in r.stderr
    assert "_node-template" not in r.stderr


def with_manifest(root: Path, lang: str) -> Path:
    (root / ".devkit").mkdir()
    (root / ".devkit/manifest.json").write_text(json.dumps({"options": {"lang": lang}}), encoding="utf-8")
    return root


@pytest.mark.parametrize(
    "lang,files,hint",
    [
        ("python", {"pyproject.toml": '[project]\nname="x"\n'}, "uv.lock: 缺少锁文件，运行 uv sync"),
        ("node", {"package.json": "{}"}, "package-lock.json: 缺少锁文件，运行 npm install 生成锁文件并提交"),
    ],
)
def test_language_project_without_lock_fails(tmp_path: Path, lang: str, files: dict, hint: str):
    root = with_manifest(project(tmp_path), lang)
    for name, text in files.items():
        (root / name).write_text(text, encoding="utf-8")
    r = run(root)
    assert r.returncode == 1
    assert f"E D003 {hint}" in r.stderr


def test_project_without_lang_missing_lock_is_not_an_error(tmp_path: Path):
    r = run(project(tmp_path, '[project]\nname="x"\n'))
    assert r.returncode == 0, r.stderr


@pytest.mark.skipif(shutil.which("npm") is None, reason="需要 npm")
def test_npm_lock_drift_reports_d003(tmp_path: Path):
    root = project(tmp_path, package={"name": "app", "version": "1.0.0"})
    subprocess.run(["npm", "install", "--package-lock-only", "--offline"], cwd=root, check=True, capture_output=True)
    assert run(root).returncode == 0
    (root / "package.json").write_text(
        json.dumps({"name": "app", "version": "1.0.0", "workspaces": ["modules/a"]}), encoding="utf-8"
    )
    (root / "modules/a").mkdir(parents=True)
    (root / "modules/a/package.json").write_text('{"name": "a", "version": "1.0.0"}', encoding="utf-8")
    r = run(root)
    assert r.returncode == 1
    assert "E D003 package-lock.json: 锁文件与 package.json 不一致，运行 npm install" in r.stderr


def test_workspace_internal_packages_need_no_ledger_entry(tmp_path: Path):
    root = project(tmp_path, package={"name": "@app/root", "devDependencies": {"@app/a": "*"}})
    (root / "modules/a").mkdir(parents=True)
    (root / "modules/a/package.json").write_text(json.dumps({"name": "@app/a"}), encoding="utf-8")
    r = run(root)
    assert r.returncode == 0, r.stderr


def test_this_repository_passes():
    r = run(REPO)
    assert r.returncode == 0, r.stderr
