"""把包内 runtime 脚本复制到项目 toolkit/scripts/，并检查副本是否最新（ADR 0016）。"""

from __future__ import annotations

from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path


@dataclass
class VendorReport:
    """--check 的比对结果。"""

    missing: list[str] = field(default_factory=list)
    differ: list[str] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not (self.missing or self.differ)


def runtime_sources() -> dict[str, bytes]:
    """包内 devkit/runtime/ 下除 __init__.py 外的全部 .py：文件名 -> 内容。"""
    out: dict[str, bytes] = {}
    for item in resources.files("devkit.runtime").iterdir():
        if item.is_file() and item.name.endswith(".py") and item.name != "__init__.py":
            out[item.name] = item.read_bytes()
    return dict(sorted(out.items()))


def scripts_dir(root: Path) -> Path:
    return root / "toolkit" / "scripts"


def vendor(root: Path) -> list[str]:
    """复制运行时到 <root>/toolkit/scripts/，返回写入的相对路径。"""
    dest = scripts_dir(root)
    dest.mkdir(parents=True, exist_ok=True)
    written = []
    for name, data in runtime_sources().items():
        (dest / name).write_bytes(data)
        written.append(f"toolkit/scripts/{name}")
    return written


def check(root: Path) -> VendorReport:
    """只比对不写入；toolkit/scripts/ 里多出的 .py 记入 extra（仅提示）。"""
    dest = scripts_dir(root)
    report = VendorReport()
    sources = runtime_sources()
    for name, data in sources.items():
        f = dest / name
        if not f.is_file():
            report.missing.append(name)
        elif f.read_bytes() != data:
            report.differ.append(name)
    if dest.is_dir():
        report.extra = sorted(f.name for f in dest.glob("*.py") if f.name not in sources)
    return report
