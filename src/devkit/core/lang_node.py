"""Node 登记函数（ADR 0020、0021）：把节点路径登记到根 package.json 的 workspaces 列表。"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from devkit.core.registrars import NodeNames

INSTALL_TIMEOUT = 180


class NodeRegistrar:
    def plan(self, root: Path, names: NodeNames) -> dict[str, str]:
        from devkit.core.registrars import NodeError  # 延迟导入：registrars 末尾会反过来导入本模块

        try:
            data = json.loads((root / "package.json").read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise NodeError(f"读不到或无法解析根 package.json：{e}") from e
        ws = data.get("workspaces") if isinstance(data, dict) else None
        if not isinstance(ws, list):
            raise NodeError("根 package.json 里没有 workspaces 列表；按模板恢复这一段后再试")
        entry = f"modules/{names.path}"
        if entry in ws:
            raise NodeError(f"workspaces 里已有 {entry}")
        ws.append(entry)
        return {"package.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n"}

    def post(self, root: Path) -> list[str]:
        hint = "请手动运行 npm install"
        npm = shutil.which("npm")
        if not npm:
            return [f"警告：找不到 npm，{hint}"]
        cmd = [npm, "install", "--no-audit", "--no-fund", "--prefer-offline"]
        try:
            p = subprocess.run(cmd, cwd=root, text=True, capture_output=True, timeout=INSTALL_TIMEOUT)
        except (OSError, subprocess.TimeoutExpired) as e:
            return [f"警告：npm install 未完成（{e}），{hint}"]
        if p.returncode != 0:
            last = (p.stderr.strip().splitlines() or ["无输出"])[-1]
            return [f"警告：npm install 失败（{last}），{hint}"]
        return ["已运行 npm install，新节点包可导入"]
