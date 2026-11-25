"""定位 devkit 管理的项目根目录。"""

from __future__ import annotations

import subprocess
from pathlib import Path

MARKERS = ("toolkit/agents.toml", "docs/INDEX.md")


def find_root(start: Path | None = None) -> Path:
    """从 start（默认当前目录）向上找第一个含项目标记的目录；找不到时用 git 仓库根，再不行用 start。"""
    start = (start or Path.cwd()).resolve()
    for d in (start, *start.parents):
        if any((d / m).exists() for m in MARKERS):
            return d
    r = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=start, text=True, capture_output=True)
    if r.returncode == 0 and r.stdout.strip():
        return Path(r.stdout.strip())
    return start
