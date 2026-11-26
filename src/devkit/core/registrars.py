"""节点登记函数（ADR 0021）：node add 后把新节点登记到语言的根文件里。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


class NodeError(Exception):
    """新增节点的前置条件不满足。"""


@dataclass
class NodeNames:
    path: str  # domains/todo
    module: str  # todo_domains_todo
    package: str  # @todo/domains-todo


class Registrar(Protocol):
    def plan(self, root: Path, names: NodeNames) -> dict[str, str]:
        """返回要写的根文件新内容（相对路径 -> 文本）。纯函数；找不到要改的段落抛 NodeError。"""
        ...

    def post(self, root: Path) -> list[str]:
        """全部文件写完后运行（如 uv sync），返回提示行；失败时返回警告行而不是抛异常。"""
        ...


REGISTRARS: dict[str, Registrar] = {}


def _register_builtin() -> None:
    from devkit.core.lang_node import NodeRegistrar
    from devkit.core.lang_python import PythonRegistrar  # 放在函数里：lang_python 要导入本模块的 NodeError

    REGISTRARS["python"] = PythonRegistrar()
    REGISTRARS["node"] = NodeRegistrar()


_register_builtin()
