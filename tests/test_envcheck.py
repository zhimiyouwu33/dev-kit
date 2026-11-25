"""锁文件与环境漂移检查 envcheck.py（K11、K12）。没有 uv 时整体跳过；只用 --offline 的 uv 操作。"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import RUNTIME

sys.path.insert(0, str(RUNTIME))
import envcheck  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="需要 uv")

PYPROJECT = '[project]\nname = "demo"\nversion = "0.1"\nrequires-python = ">=3.12"\ndependencies = [{deps}]\n'


def uv(root: Path, *args: str) -> None:
    p = subprocess.run(["uv", *args, "--offline"], cwd=root, text=True, capture_output=True)
    if p.returncode != 0:
        pytest.skip(f"离线 uv {args[0]} 不可用：{p.stderr.strip()[-200:]}")


def make_project(tmp_path: Path, deps: str = "") -> Path:
    root = tmp_path / "demo"
    root.mkdir()
    (root / "pyproject.toml").write_text(PYPROJECT.format(deps=deps), encoding="utf-8")
    uv(root, "lock")
    return root


def script(name: str) -> str:
    return str(RUNTIME / name)


def test_lock_ok_then_stale(tmp_path: Path) -> None:
    root = make_project(tmp_path)
    assert envcheck.lock_status(root)[0] == "ok"
    (root / "pyproject.toml").write_text(PYPROJECT.format(deps="").replace(">=3.12", ">=3.13"), encoding="utf-8")
    state, msg = envcheck.lock_status(root)
    assert state == "stale" and "uv lock" in msg
    p = subprocess.run([sys.executable, script("deps_check.py"), "--root", str(root)], text=True, capture_output=True)
    assert p.returncode == 1
    assert "E D003 uv.lock: 锁文件与 pyproject.toml 不一致，运行 uv lock" in p.stderr


def test_skipped_without_lock(tmp_path: Path) -> None:
    root = tmp_path / "bare"
    root.mkdir()
    (root / "pyproject.toml").write_text(PYPROJECT.format(deps=""), encoding="utf-8")
    assert envcheck.lock_status(root)[0] == "skipped"
    assert envcheck.env_status(root)[0] == "skipped"


def test_skipped_without_venv(tmp_path: Path) -> None:
    root = make_project(tmp_path)
    assert envcheck.env_status(root)[0] == "skipped"


def test_env_ok_then_drift(tmp_path: Path) -> None:
    root = make_project(tmp_path, deps='"iniconfig"')
    uv(root, "sync")
    assert envcheck.env_status(root)[0] == "ok"
    for d in (root / ".venv").glob("lib/*/site-packages/iniconfig*"):
        shutil.rmtree(d)
    state, msg = envcheck.env_status(root)
    assert state == "drift" and "uv sync" in msg
    p = subprocess.run(
        [sys.executable, script("run_tests.py"), "--root", str(root), "--cmd", f"{sys.executable} -c pass"],
        text=True,
        capture_output=True,
    )
    assert p.stdout.splitlines()[0] == "环境：与锁文件不一致，先运行 uv sync"


def test_uv_missing_is_skipped(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = make_project(tmp_path)
    monkeypatch.setattr(shutil, "which", lambda _name: None)
    assert envcheck.lock_status(root)[0] == "skipped"
    assert envcheck.env_status(root)[0] == "skipped"
