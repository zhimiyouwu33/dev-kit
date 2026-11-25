"""devkit lint：文档与命名检查，直接调用 runtime.docs_lint。"""

import argparse
from pathlib import Path

from devkit.core.project import find_root
from devkit.runtime import docs_lint


def register(subparsers: argparse._SubParsersAction) -> None:
    p = subparsers.add_parser("lint", help="文档与命名检查")
    p.add_argument("--root", default=None, help="项目根目录（默认自动查找）")
    p.add_argument("--hook", action="store_true", help="hook 模式：只在有错误时输出到 stderr 并退出 2")
    p.add_argument("--strict", action="store_true", help="警告也算失败")
    p.add_argument("--placeholders", action="store_true", help="报告未替换的 {{...}} 占位符")
    p.add_argument("--mermaid", action="store_true", help="用 mmdc 校验 .mmd")
    p.set_defaults(func=run)


def run(args: argparse.Namespace) -> int:
    root = Path(args.root) if args.root else find_root()
    argv = ["--root", str(root)]
    argv += [f for f in ("--hook", "--strict", "--placeholders", "--mermaid") if getattr(args, f.lstrip("-"))]
    return docs_lint.main(argv)
