"""种子测试的共用夹具：复制种子模板到临时目录，在副本里调用脚本。

种子 `seed/toolkit-template/` 只读，测试一律在副本上进行。
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SEED = REPO / "seed" / "toolkit-template"
RUNTIME = REPO / "src" / "devkit" / "runtime"


def run_script(proj: Path, script: str, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    """在项目副本里运行 toolkit/scripts/<script>，返回完成的进程。"""
    return subprocess.run(
        [sys.executable, str(proj / "toolkit" / "scripts" / script), *args],
        cwd=cwd or proj,
        text=True,
        capture_output=True,
    )


def git(proj: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=proj, text=True, capture_output=True, check=check)


@pytest.fixture
def proj(tmp_path: Path) -> Path:
    """种子模板的一份干净副本。"""
    dst = tmp_path / "proj"
    shutil.copytree(SEED, dst, ignore=shutil.ignore_patterns("__pycache__"))
    overlay_runtime(dst)
    return dst


def overlay_runtime(proj: Path) -> None:
    """把 src/devkit/runtime/ 里已迁移的脚本覆盖到副本的 toolkit/scripts/，让已有测试检验新代码（ADR 0016）。"""
    for f in RUNTIME.glob("*.py"):
        if f.name != "__init__.py":
            shutil.copy2(f, proj / "toolkit" / "scripts" / f.name)


@pytest.fixture
def repo(proj: Path) -> Path:
    """已初始化并完成首次提交的种子副本，默认分支为 main。"""
    git(proj, "init", "-q", "-b", "main")
    git(proj, "config", "user.name", "test")
    git(proj, "config", "user.email", "test@example.invalid")
    git(proj, "config", "commit.gpgsign", "false")
    git(proj, "add", "-A")
    git(proj, "commit", "-q", "-m", "chore: init")
    return proj
