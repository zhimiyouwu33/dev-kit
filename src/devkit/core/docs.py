"""从 devkit 自己的命令解析器生成命令参考 docs/agents/devkit-commands.md。"""

from __future__ import annotations

import argparse
from pathlib import Path

DEFAULT_OUT = "docs/agents/devkit-commands.md"

HEADER = """# devkit 命令参考

<!-- 由 devkit docs 生成，不要手改；请修改 src/devkit/commands/ 里的命令定义后运行 devkit docs -->

本文件列出 devkit 的全部子命令、用法与参数，顺序固定。叙述性说明见 `docs/manual/`。
"""


def _squash(text: str) -> str:
    """折叠空白，使输出不依赖终端宽度。"""
    return " ".join(text.split())


def _subparsers_action(parser: argparse.ArgumentParser) -> argparse._SubParsersAction | None:
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            return action
    return None


def _children(action: argparse._SubParsersAction) -> list[tuple[str, str, argparse.ArgumentParser]]:
    helps = {a.dest: (a.help or "") for a in action._choices_actions}
    return [(name, helps.get(name, ""), sub) for name, sub in action.choices.items()]


def _default_text(action: argparse.Action) -> str:
    if action.required:
        return "必填"
    if isinstance(action, argparse._StoreTrueAction):
        return "关"
    if action.default is None or action.default == argparse.SUPPRESS:
        return "无"
    return f"`{action.default}`"


def _arg_rows(parser: argparse.ArgumentParser) -> list[str]:
    rows = []
    for action in parser._actions:
        if isinstance(action, (argparse._HelpAction, argparse._SubParsersAction)):
            continue
        name = ", ".join(action.option_strings) or action.dest
        text = _squash(action.help or "")
        if action.choices:
            text += f"（可选：{', '.join(map(str, action.choices))}）"
        rows.append(f"| `{name}` | {text.replace('|', '/')} | {_default_text(action)} |")
    return rows


def _section(level: int, title: str, summary: str, parser: argparse.ArgumentParser) -> list[str]:
    usage = _squash(parser.format_usage()).removeprefix("usage: ")
    lines = [
        f"{'#' * level} {title}",
        "",
        f"用途：{summary or '无说明'}。".replace("。。", "。"),
        "",
        f"用法：`{usage}`",
        "",
    ]
    rows = _arg_rows(parser)
    if rows:
        lines += ["| 参数 | 说明 | 默认值 |", "|---|---|---|", *rows, ""]
    return lines


def _walk(parser: argparse.ArgumentParser, prefix: str, level: int) -> list[str]:
    action = _subparsers_action(parser)
    if action is None:
        return []
    lines: list[str] = []
    for name, summary, sub in _children(action):
        title = f"{prefix} {name}"
        lines += _section(level, title, summary, sub)
        lines += _walk(sub, title, min(level + 1, 3))
    return lines


def render_commands() -> str:
    """生成命令参考全文；同一份代码多次生成结果相同。"""
    from devkit.cli import build_parser

    body = _walk(build_parser(), "devkit", 2)
    return HEADER + "\n" + "\n".join(body).rstrip() + "\n"


def sync(root: Path, out: Path | None = None, check: bool = False) -> tuple[bool, Path]:
    """写入（或检查）命令参考；返回（是否最新，目标路径）。check 时不写文件。"""
    path = out if out is not None else root / DEFAULT_OUT
    if not path.is_absolute():
        path = root / path
    text = render_commands()
    current = path.read_text(encoding="utf-8") if path.is_file() else None
    if current == text:
        return True, path
    if not check:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return False, path
