"""结构性迁移登记表（ADR 0017）。

每项为 (起始版本, 目标版本, 函数)；函数签名 fn(root: Path) -> None，直接修改项目目录。
升级时，目标版本落在 (清单 template_version, 新版本] 区间内的迁移按目标版本顺序执行，早于文件升级。
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

Migration = tuple[str, str, Callable[[Path], None]]

MIGRATIONS: list[Migration] = []


_VERSION = re.compile(
    r"(?P<release>[0-9]+(?:\.[0-9]+)*)"
    r"(?:(?P<pre>a|b|rc)(?P<number>[0-9]+))?"
    r"(?:\.post(?P<post>[0-9]+))?(?:\.dev(?P<dev>[0-9]+))?"
    r"(?:\+(?P<local>[a-zA-Z0-9]+(?:[._-][a-zA-Z0-9]+)*))?"
)


def version_key(text: str) -> tuple:
    """Compare the release, prerelease, dev/post and local forms understood by Kit."""
    match = _VERSION.fullmatch(text) if isinstance(text, str) else None
    if not match:
        raise ValueError(f"无法识别模板或程序版本 {text!r}，请核对清单与固定安装来源")
    release = [int(n) for n in match["release"].split(".")]
    while len(release) > 1 and release[-1] == 0:
        release.pop()
    stage = {"a": 0, "b": 1, "rc": 2, None: 3}[match["pre"]]
    if match["dev"] is not None and match["pre"] is None and match["post"] is None:
        stage = -1
    local = tuple(
        (1, int(part)) if part.isdigit() else (0, part.lower())
        for part in re.split(r"[._-]", match["local"] or "")
        if part
    )
    return (
        tuple(release),
        stage,
        int(match["number"] or 0),
        int(match["post"] or -1),
        (1, 0) if match["dev"] is None else (0, int(match["dev"])),
        local,
    )


def select_migrations(migrations: list[Migration], old: str, new: str) -> list[Migration]:
    """目标版本落在 (old, new] 区间内的迁移，按目标版本排序。"""
    picked = [m for m in migrations if version_key(old) < version_key(m[1]) <= version_key(new)]
    return sorted(picked, key=lambda m: version_key(m[1]))
