"""读写 release.lock：简单的 YAML 风格文本，只用标准库手写解析（ADR 0006、0010）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

LOCK_NAME = "release.lock"
SECTIONS = ("contracts", "modules")


@dataclass
class Lock:
    release: str
    date: str
    contracts: dict[str, str] = field(default_factory=dict)
    modules: dict[str, str] = field(default_factory=dict)
    verified_by: str = ""
    rollback_of: str | None = None  # 被回退掉的那次发布（ADR 0010）
    restored_from: str | None = None  # 恢复到的目标发布


def parse(text: str) -> Lock:
    """解析 release.lock 文本；`#` 开头的行与空行忽略。"""
    scalars: dict[str, str] = {}
    maps: dict[str, dict[str, str]] = {name: {} for name in SECTIONS}
    section: str | None = None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        key, _, value = raw.strip().partition(":")
        key, value = key.strip(), value.strip()
        if raw[0] in " \t" and section is not None:
            maps[section][key] = value
        elif key in SECTIONS and not value:
            section = key
        else:
            section = None
            scalars[key] = value
    return Lock(
        release=scalars.get("release", ""),
        date=scalars.get("date", ""),
        contracts=maps["contracts"],
        modules=maps["modules"],
        verified_by=scalars.get("verified_by", ""),
        rollback_of=scalars.get("rollback_of") or None,
        restored_from=scalars.get("restored_from") or None,
    )


def render(lock: Lock) -> str:
    """按固定键顺序写出：release、date、contracts、modules、verified_by、rollback_of、restored_from。"""
    lines = [f"release: {lock.release}", f"date: {lock.date}", "contracts:"]
    lines += [f"  {k}: {v}" for k, v in sorted(lock.contracts.items())]
    lines.append("modules:")
    lines += [f"  {k}: {v}" for k, v in sorted(lock.modules.items())]
    lines.append(f"verified_by: {lock.verified_by}")
    if lock.rollback_of:
        lines.append(f"rollback_of: {lock.rollback_of}")
    if lock.restored_from:
        lines.append(f"restored_from: {lock.restored_from}")
    return "\n".join(lines) + "\n"


def read(path: Path) -> Lock:
    return parse(path.read_text(encoding="utf-8"))


def write(path: Path, lock: Lock) -> None:
    path.write_text(render(lock), encoding="utf-8")
