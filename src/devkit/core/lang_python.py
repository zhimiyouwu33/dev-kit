"""Python 登记函数（ADR 0019、0021）：把节点包登记到根 pyproject.toml 的 packages 列表。"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from devkit.core.registrars import NodeNames

MARKER = "# devkit node add 在这里登记节点包，一行一个"
PACKAGES_RE = re.compile(r"packages\s*=\s*\[")
SYNC_TIMEOUT = 120


def _insert(text: str, names: NodeNames) -> str:
    from devkit.core.registrars import NodeError  # 延迟导入：registrars 末尾会反过来导入本模块

    lines = text.split("\n")
    marks = [i for i, ln in enumerate(lines) if ln.strip() == MARKER]
    if not marks:
        raise NodeError(f"pyproject.toml 里找不到固定注释「{MARKER}」；按模板恢复这一段后再试")
    start = marks[0] + 1
    if start >= len(lines) or not PACKAGES_RE.match(lines[start].strip()):
        raise NodeError("pyproject.toml 里固定注释后面不是 `packages = [` 段落；按模板恢复这一段后再试")
    entry = f'    "modules/{names.path}/src/{names.module}",'
    end = start + 1
    while end < len(lines) and lines[end].strip() != "]":
        if lines[end].strip() == entry.strip():
            raise NodeError(f"packages 里已有 {entry.strip()}")
        end += 1
    if end >= len(lines):
        raise NodeError("pyproject.toml 的 packages 列表没有结束的 `]` 行")
    lines.insert(end, entry)
    return "\n".join(lines)


class PythonRegistrar:
    def plan(self, root: Path, names: NodeNames) -> dict[str, str]:
        from devkit.core.registrars import NodeError

        p = root / "pyproject.toml"
        try:
            text = p.read_text(encoding="utf-8")
        except OSError as e:
            raise NodeError(f"读不到根 pyproject.toml：{e}") from e
        return {"pyproject.toml": _insert(text, names)}

    def post(self, root: Path) -> list[str]:
        hint = "请手动运行 uv sync"
        uv = shutil.which("uv")
        if not uv:
            return [f"警告：找不到 uv，{hint}"]
        try:
            p = subprocess.run([uv, "sync"], cwd=root, text=True, capture_output=True, timeout=SYNC_TIMEOUT)
        except (OSError, subprocess.TimeoutExpired) as e:
            return [f"警告：uv sync 未完成（{e}），{hint}"]
        if p.returncode != 0:
            last = (p.stderr.strip().splitlines() or ["无输出"])[-1]
            return [f"警告：uv sync 失败（{last}），{hint}"]
        return ["已运行 uv sync，新节点包可导入"]
