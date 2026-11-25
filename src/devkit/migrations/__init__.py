"""结构性迁移登记表（ADR 0017）。

每项为 (起始版本, 目标版本, 函数)；函数签名 fn(root: Path) -> None，直接修改项目目录。
升级时，目标版本落在 (清单 template_version, 新版本] 区间内的迁移按目标版本顺序执行，早于文件升级。
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

Migration = tuple[str, str, Callable[[Path], None]]

MIGRATIONS: list[Migration] = []
