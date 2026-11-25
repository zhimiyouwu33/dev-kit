"""三方合并的唯一适配函数（ADR 0009）：只在这里调用 git merge-file，以后可整体替换。"""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

LABELS = ("当前", "基线", "新版")


class MergeError(Exception):
    """git merge-file 自身出错（不是冲突）。"""


def merge3(current: bytes, base: bytes, new: bytes) -> tuple[bytes, int]:
    """三方合并，返回（合并结果, 冲突数）；冲突数为 0 表示干净合并，有冲突时结果带冲突标记。"""
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name, data in (("current", current), ("base", base), ("new", new)):
            p = Path(tmp) / name
            p.write_bytes(data)
            paths.append(str(p))
        cmd = ["git", "merge-file", "-p"]
        for label in LABELS:
            cmd += ["-L", label]
        r = subprocess.run([*cmd, *paths], capture_output=True)
    if r.returncode < 0 or r.returncode > 127:
        raise MergeError(f"git merge-file 出错（退出码 {r.returncode}）：{r.stderr.decode('utf-8', 'replace')}")
    return r.stdout, r.returncode
