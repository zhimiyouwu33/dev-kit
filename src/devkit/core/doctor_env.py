"""doctor 的环境类检查：python3、git、uv、可选工具。"""

from __future__ import annotations

import json
import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

from devkit.core.doctor_types import FAIL, OK, WARN, Check
from devkit.runtime import envcheck

MIN_PYTHON = (3, 12)
PROBE = "import sys; print(*sys.version_info[:3])"


def probe_python3() -> tuple[int, ...] | None:
    """PATH 上 python3 的版本；找不到或无法运行返回 None。"""
    exe = shutil.which("python3")
    if not exe:
        return None
    try:
        p = subprocess.run([exe, "-c", PROBE], text=True, capture_output=True, timeout=10)
        return tuple(int(x) for x in p.stdout.split())
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def check_python3(probe: Callable[[], tuple[int, ...] | None]) -> Check:
    name = "系统 python3"
    want = ".".join(map(str, MIN_PYTHON))
    ver = probe()
    if not ver:
        return Check(
            name, FAIL, "PATH 上没有可用的 python3（git 钩子与 hook 直接调用它）", f"安装 Python {want} 或更高版本"
        )
    text = ".".join(map(str, ver))
    if tuple(ver[:2]) < MIN_PYTHON:
        return Check(name, FAIL, f"版本 {text} 低于 {want}", f"把 PATH 上的 python3 升级到 {want} 或更高版本")
    return Check(name, OK, f"版本 {text}")


def _git(root: Path, *args: str) -> subprocess.CompletedProcess | None:
    try:
        return subprocess.run(["git", *args], cwd=root, text=True, capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None


def check_git(root: Path) -> list[Check]:
    if not shutil.which("git"):
        return [Check("git", FAIL, "找不到 git", "安装 git")]
    out = [Check("git", OK, "git 可用")]
    r = _git(root, "rev-parse", "--is-inside-work-tree")
    if r is None or r.returncode != 0:
        out.append(Check("git 仓库", FAIL, f"{root} 不在 git 仓库里", f"git init {root}"))
        return out
    out.append(Check("git 仓库", OK, "当前在 git 仓库里"))
    h = _git(root, "config", "--get", "core.hooksPath")
    value = h.stdout.strip() if h is not None and h.returncode == 0 else ""
    if value == "githooks":
        out.append(Check("git 钩子路径", OK, "core.hooksPath 为 githooks"))
    else:
        out.append(
            Check(
                "git 钩子路径",
                FAIL,
                f"core.hooksPath 是 {value or '未设置'}，应为 githooks",
                "git config core.hooksPath githooks",
            )
        )
    return out


def check_uv(root: Path) -> list[Check]:
    if not (root / "uv.lock").is_file():
        return []
    if not shutil.which("uv"):
        return [Check("uv", FAIL, "项目有 uv.lock 但找不到 uv", "安装 uv：https://docs.astral.sh/uv/")]
    out = [Check("uv", OK, "uv 可用")]
    state, msg = envcheck.lock_status(root)
    if state == "stale":
        out.append(Check("锁文件", WARN, msg, envcheck.FIX_LOCK))
    else:
        out.append(Check("锁文件", OK, msg))
    state, msg = envcheck.env_status(root)
    if state == "drift":
        out.append(Check("本地环境", WARN, msg, envcheck.FIX_SYNC))
    else:
        out.append(Check("本地环境", OK, msg))
    return out


def check_optional_tools() -> Check:
    if shutil.which("mmdc"):
        return Check("mmdc", OK, "mermaid-cli 可用，图的语法可校验")
    return Check("mmdc", WARN, "没有 mmdc，图的语法无法校验", "npm install -g @mermaid-js/mermaid-cli")


def check_lang_python(root: Path) -> list[Check]:
    """清单记录 lang=python 时：根 pyproject.toml 与 uv 都必须在。"""
    try:
        opts = json.loads((root / ".devkit/manifest.json").read_text(encoding="utf-8")).get("options")
    except (OSError, ValueError, AttributeError):
        return []
    if not isinstance(opts, dict) or opts.get("lang") != "python":
        return []
    out = []
    if (root / "pyproject.toml").is_file():
        out.append(Check("Python 根项目", OK, "根 pyproject.toml 在"))
    else:
        out.append(Check("Python 根项目", FAIL, "清单记录 lang=python，但缺少根 pyproject.toml", "devkit upgrade"))
    if shutil.which("uv"):
        out.append(Check("uv（Python 模板）", OK, "uv 可用"))
    else:
        out.append(
            Check("uv（Python 模板）", FAIL, "Python 模板要用 uv，但找不到", "安装 uv：https://docs.astral.sh/uv/")
        )
    return out


MIN_NODE = 24


def _node_major(exe: str) -> int | None:
    try:
        p = subprocess.run([exe, "--version"], text=True, capture_output=True, timeout=10)
        return int(p.stdout.strip().lstrip("v").split(".")[0])
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def check_lang_node(root: Path) -> list[Check]:
    """清单记录 lang=node 时：根 package.json、node（>=24）与 npm 都必须在。"""
    try:
        opts = json.loads((root / ".devkit/manifest.json").read_text(encoding="utf-8")).get("options")
    except (OSError, ValueError, AttributeError):
        return []
    if not isinstance(opts, dict) or opts.get("lang") != "node":
        return []
    out = []
    if (root / "package.json").is_file():
        out.append(Check("Node 根项目", OK, "根 package.json 在"))
    else:
        out.append(Check("Node 根项目", FAIL, "清单记录 lang=node，但缺少根 package.json", "devkit upgrade"))
    name = "node（Node 模板）"
    node = shutil.which("node")
    major = _node_major(node) if node else None
    if not node:
        out.append(Check(name, FAIL, "Node 模板要用 node，但找不到", f"安装 Node {MIN_NODE} 或更高版本"))
    elif major is None or major < MIN_NODE:
        shown = "无法识别" if major is None else f"主版本 {major}"
        out.append(Check(name, FAIL, f"node {shown}，低于 {MIN_NODE}", f"升级到 Node {MIN_NODE} 或更高版本"))
    else:
        out.append(Check(name, OK, f"node 主版本 {major}"))
    if shutil.which("npm"):
        out.append(Check("npm（Node 模板）", OK, "npm 可用"))
    else:
        out.append(Check("npm（Node 模板）", FAIL, "Node 模板要用 npm，但找不到", "安装 npm（随 Node 提供）"))
    return out
