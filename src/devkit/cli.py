"""devkit 命令行入口：自动发现 commands 包下的子命令模块。"""

import argparse
import importlib
import pkgutil
import sys
from collections.abc import Sequence
from types import ModuleType

from devkit import __version__


def discover(package: ModuleType) -> list[ModuleType]:
    """按名字排序返回包内的子命令模块，跳过下划线开头的；缺 register 或 run 抛 TypeError。"""
    names = sorted(
        info.name.rsplit(".", 1)[-1]
        for info in pkgutil.iter_modules(package.__path__)
        if not info.name.rsplit(".", 1)[-1].startswith("_")
    )
    modules = []
    for name in names:
        module = importlib.import_module(f"{package.__name__}.{name}")
        for attr in ("register", "run"):
            if not hasattr(module, attr):
                raise TypeError(f"子命令模块 {module.__name__} 缺少 {attr}")
        modules.append(module)
    return modules


def build_parser(package: ModuleType | None = None) -> argparse.ArgumentParser:
    """构建顶层解析器，并注册 package（默认 devkit.commands）下的全部子命令。"""
    if package is None:
        from devkit import commands as package
    parser = argparse.ArgumentParser(prog="devkit", description="面向 AI 协作开发的项目工具箱")
    parser.add_argument("--version", action="version", version=f"devkit {__version__}")
    subparsers = parser.add_subparsers(dest="command", metavar="<命令>")
    for module in discover(package):
        module.register(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """入口：无子命令时把帮助打印到 stderr 并返回 2，否则返回子命令的退出码。"""
    parser = build_parser()
    args = parser.parse_args(argv)
    func = getattr(args, "func", None)
    if func is None:
        parser.print_help(sys.stderr)
        return 2
    return func(args)
