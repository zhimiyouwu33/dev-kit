#!/usr/bin/env python3
"""锁文件与本地环境检查（需求 K11、K12，ADR 0012）。只用标准库。

对 uv 的调用都收在本文件里；换锁定工具只改这里。两个函数都不抛异常：
uv 不可用、超时、返回意外退出码，一律归为 skipped 并说明原因。
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

TIMEOUT = 60  # 默认秒数；session_brief 传更短的值
FIX_LOCK = "uv lock"
FIX_SYNC = "uv sync"


def _uv(root: Path, *args: str, timeout: int = TIMEOUT) -> tuple[int, str] | str:
    """运行 uv；成功返回 (退出码, 输出)，无法运行返回说明文字。"""
    uv = shutil.which("uv")
    if not uv:
        return "uv 不可用"
    try:
        p = subprocess.run([uv, *args], cwd=root, text=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return f"uv 超时（{timeout}s）"
    except OSError as e:
        return f"uv 无法运行：{e}"
    return p.returncode, (p.stdout + p.stderr).strip()


def _last_line(text: str) -> str:
    lines = text.splitlines()
    return lines[-1].strip() if lines else "无输出"


def lock_status(root: Path, timeout: int = TIMEOUT) -> tuple[str, str]:
    """锁文件是否与 pyproject.toml 一致：("ok"|"stale"|"skipped", 说明)。"""
    root = Path(root)
    if not (root / "pyproject.toml").is_file():
        return "skipped", "没有 pyproject.toml"
    if not (root / "uv.lock").is_file():
        return "skipped", "没有 uv.lock"
    r = _uv(root, "lock", "--check", "--offline", timeout=timeout)
    if isinstance(r, str):
        return "skipped", r
    code, out = r
    if code == 0:
        return "ok", "锁文件与 pyproject.toml 一致"
    if code == 1:
        return "stale", f"锁文件与 pyproject.toml 不一致，运行 {FIX_LOCK}"
    return "skipped", f"uv lock --check 退出码 {code}：{_last_line(out)}"


def env_status(root: Path, timeout: int = TIMEOUT) -> tuple[str, str]:
    """本地 .venv 是否与锁文件一致：("ok"|"drift"|"skipped", 说明)。

    用 `uv sync --check --offline --frozen`（uv 0.11.13 实测）：--check 只检查不改动，
    漂移时退出码 1；--frozen 不重新解析锁文件（锁文件是否过期由 lock_status 负责）；
    --offline 不联网。
    """
    root = Path(root)
    if not (root / "uv.lock").is_file():
        return "skipped", "没有 uv.lock"
    if not (root / ".venv").is_dir():
        return "skipped", "没有 .venv"
    r = _uv(root, "sync", "--check", "--offline", "--frozen", timeout=timeout)
    if isinstance(r, str):
        return "skipped", r
    code, out = r
    if code == 0:
        return "ok", "环境与锁文件一致"
    if code == 1:
        return "drift", f"环境与锁文件不一致，先运行 {FIX_SYNC}"
    return "skipped", f"uv sync --check 退出码 {code}：{_last_line(out)}"


def npm_lock_status(root: Path, timeout: int = TIMEOUT) -> tuple[str, str]:
    """package-lock.json 是否与 package.json 一致：("ok"|"stale"|"skipped", 说明)。

    用 `npm ci --dry-run --offline`（npm 11.16.0 实测，ADR 0020）：漂移时退出码 1、不改文件、不联网。
    """
    root = Path(root)
    if not (root / "package.json").is_file():
        return "skipped", "没有 package.json"
    if not (root / "package-lock.json").is_file():
        return "skipped", "没有 package-lock.json"
    npm = shutil.which("npm")
    if not npm:
        return "skipped", "npm 不可用"
    try:
        p = subprocess.run(
            [npm, "ci", "--dry-run", "--offline"], cwd=root, text=True, capture_output=True, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        return "skipped", f"npm 超时（{timeout}s）"
    except OSError as e:
        return "skipped", f"npm 无法运行：{e}"
    if p.returncode == 0:
        return "ok", "锁文件与 package.json 一致"
    if p.returncode == 1:
        return "stale", "锁文件与 package.json 不一致，运行 npm install"
    return "skipped", f"npm ci --dry-run 退出码 {p.returncode}：{_last_line(p.stdout + p.stderr)}"
