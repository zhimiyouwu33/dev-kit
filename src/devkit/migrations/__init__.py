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


def _ver(v: str) -> tuple:
    v = v.partition("+")[0]
    m = re.match(r"(\d+(?:\.\d+)*)(.*)", v)
    if not m:
        raise ValueError(f"无法识别的版本号：{v}")
    rel = tuple(int(x) for x in m.group(1).split("."))
    suffix = m.group(2)
    pre = re.fullmatch(r"(\.dev|a)(\d+)", suffix)
    if pre:
        return (rel + (0,) * (4 - len(rel)), 0 if pre[1] == ".dev" else 1, int(pre[2]))
    return (rel + (0,) * (4 - len(rel)), 2, 0)


def select_migrations(migrations: list[Migration], old: str, new: str) -> list[Migration]:
    """目标版本落在 (old, new] 区间内的迁移，按目标版本排序。"""
    picked = [m for m in migrations if _ver(old) < _ver(m[1]) <= _ver(new)]
    return sorted(picked, key=lambda m: _ver(m[1]))
