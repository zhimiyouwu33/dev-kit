# 样例：按 spec/SPEC.md 与契约替换
from typing import Protocol


class Greeter(Protocol):
    """样例接口：提供方实现它，使用方只依赖它。"""

    def greet(self, name: str) -> str: ...
