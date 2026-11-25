"""doctor 的检查结果类型。"""

from __future__ import annotations

from dataclasses import dataclass

OK = "通过"
WARN = "警告"
FAIL = "失败"


@dataclass
class Check:
    """一项检查：失败与警告必须带修复命令。"""

    name: str
    status: str
    detail: str
    fix: str = ""

    def __post_init__(self) -> None:
        if self.status != OK and not self.fix:
            raise ValueError(f"检查项「{self.name}」{self.status}时必须给出修复命令")
