"""契约版本与依赖检查 contracts_check.py（C5）。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from conftest import REPO

SCRIPT = REPO / "src" / "devkit" / "runtime" / "contracts_check.py"

CONTRACT = """# 契约：{name}

- 版本：{head}
- 提供方：modules/{name}

## 变更记录
| 版本 | 日期 | 变更 | 是否破坏兼容 |
|---|---|---|---|
{rows}
"""


def contract(root: Path, name: str, head: str, rows: list[tuple[str, str]]) -> None:
    body = "\n".join(f"| {v} | 2026-11-25 | x | {b} |" for v, b in rows)
    (root / "contracts").mkdir(exist_ok=True)
    (root / "contracts" / f"{name}.md").write_text(CONTRACT.format(name=name, head=head, rows=body), encoding="utf-8")


def node(root: Path, path: str, deps: str) -> None:
    d = root / "modules" / path / "spec"
    d.mkdir(parents=True)
    (d / "SPEC.md").write_text(f"# SPEC\n\n## 依赖\n{deps}\n\n## 验收标准\n1. x\n", encoding="utf-8")


def run(root: Path):
    return subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], text=True, capture_output=True)


def test_satisfied(tmp_path: Path):
    contract(tmp_path, "todo", "0.3.1", [("0.1.0", "否"), ("0.3.1", "否")])
    node(tmp_path, "web", "- 契约 todo ^0.2")
    r = run(tmp_path)
    assert r.returncode == 0, r.stderr
    assert "问题 0" in r.stdout


def test_k001_unsatisfied(tmp_path: Path):
    contract(tmp_path, "todo", "0.1.0", [("0.1.0", "否")])
    node(tmp_path, "web", "- 契约 todo ^0.2")
    r = run(tmp_path)
    assert r.returncode == 1
    assert "E K001 modules/web/spec/SPEC.md" in r.stderr


def test_k001_major_mismatch(tmp_path: Path):
    contract(tmp_path, "todo", "2.0.0", [("1.0.0", "否"), ("2.0.0", "是")])
    node(tmp_path, "web", "- 契约 todo ^1.0")
    assert "K001" in run(tmp_path).stderr


def test_k002_breaking_without_major_bump(tmp_path: Path):
    contract(tmp_path, "todo", "1.1.0", [("1.0.0", "否"), ("1.1.0", "是")])
    r = run(tmp_path)
    assert r.returncode == 1
    assert "E K002 contracts/todo.md" in r.stderr


def test_k003_head_mismatch(tmp_path: Path):
    contract(tmp_path, "todo", "0.2.0", [("0.1.0", "否")])
    r = run(tmp_path)
    assert r.returncode == 1
    assert "E K003 contracts/todo.md" in r.stderr


def test_k004_missing_contract(tmp_path: Path):
    node(tmp_path, "web", "- 契约 ghost ^0.1")
    r = run(tmp_path)
    assert r.returncode == 1
    assert "E K004 modules/web/spec/SPEC.md" in r.stderr


def test_templates_skipped(tmp_path: Path):
    contract(tmp_path, "_template", "0.1.0", [("0.9.0", "是")])
    node(tmp_path, "_node-template", "- 契约 ghost ^0.1")
    assert run(tmp_path).returncode == 0


def test_no_contracts_passes(tmp_path: Path):
    assert run(tmp_path).returncode == 0
    node(tmp_path, "web", "（无）")
    assert run(tmp_path).returncode == 0


def test_legacy_requires_never_disappears(tmp_path):
    contract(tmp_path, "api", "1.0.0", [])
    node(tmp_path, "consumer", "- requires：api ^1.1")
    assert "K001" in run(tmp_path).stderr


def test_malformed_entries(tmp_path):
    node(tmp_path, "bad", "- 契約 api ^1.1")
    assert "K005" in run(tmp_path).stderr
