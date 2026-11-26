"""用已登记节点的模板创建变更草稿。"""

from __future__ import annotations

import argparse
import re
import sys
from contextlib import ExitStack
from datetime import date
from pathlib import Path

from devkit.core.nodes import SEGMENT, TREE
from devkit.core.project import find_root
from devkit.runtime.lint_rules import BANNED_WORDS, CHANGE_VERBS
from devkit.runtime.treelib import parse_tree

DOCUMENTS = ("proposal.md", "delta.md", "tasks.md")


def register(subparsers) -> None:
    parser = subparsers.add_parser("change", help="管理节点变更单")
    actions = parser.add_subparsers(dest="action", metavar="<动作>", required=True)
    new = actions.add_parser("new", help="从负责节点的模板创建变更草稿")
    new.add_argument("node", help="拆分树中登记的节点路径，如 domains/billing")
    new.add_argument("name", help="动词开头的变更名，如 add-export-csv")
    new.add_argument("--root", type=Path, help="项目根目录（默认自动查找）")
    new.set_defaults(func=run)


def draft_header(text: str) -> str:
    """只更新提案开头的元数据，正文中的同名字段保持原样。"""
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.splitlines(keepends=True)
    start = 1 if lines and lines[0].startswith("# ") else 0
    while start < len(lines) and not lines[start].strip():
        start += 1
    fields = {"- 状态": "草稿", "- 确认": ""}
    missing = fields.copy()
    for index in range(start, len(lines)):
        label, separator, _ = lines[index].partition("：")
        if not separator or not label.startswith("- "):
            break
        if label in fields:
            lines[index] = f"{label}：{fields[label]}{newline}"
            missing.pop(label, None)
    if start and not lines[start - 1].endswith("\n"):
        lines[start - 1] += newline
    lines[start:start] = [f"{label}：{value}{newline}" for label, value in missing.items()]
    return "".join(lines)


def create(root: Path, node: str, name: str) -> Path:
    if not re.fullmatch(rf"{SEGMENT}(?:/{SEGMENT})*", node):
        raise ValueError(f"节点路径不合法：{node}")
    words = name.split("-")
    if not re.fullmatch(r"[a-z]+(?:-[a-z0-9]+){1,2}", name) or words[0] not in CHANGE_VERBS:
        raise ValueError("变更名应为动词加一至两个短横线分隔的词，见 docs/NAMING.md")
    if BANNED_WORDS.intersection(words):
        raise ValueError(f"变更名含禁用词：{name}")
    nodes, _ = parse_tree(root / TREE)
    if not any(entry.id == node for entry in nodes):
        raise ValueError(f"拆分树未登记节点：{node}")

    changes = root / "modules" / node / "changes"
    template = changes / "_template"
    if template.resolve() != template:
        raise ValueError(f"变更目录或模板路径包含符号链接：{template}")
    target = changes / name
    rendered = {}
    today = date.today().isoformat()
    for filename in DOCUMENTS:
        source = template / filename
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"缺少常规模板文件：{source}")
        content = source.read_bytes().decode("utf-8")
        if filename == "proposal.md":
            content = draft_header(content)
        rendered[filename] = content.replace("{{需求名}}", name).replace("{{日期}}", today).encode("utf-8")

    try:
        target.mkdir()
    except FileExistsError as exc:
        raise ValueError(f"变更单目标已存在：{target.relative_to(root)}") from exc
    with ExitStack() as rollback:
        rollback.callback(target.rmdir)
        for filename, data in rendered.items():
            dest = target / filename
            with dest.open("xb") as file:
                rollback.callback(dest.unlink)
                file.write(data)
        rollback.pop_all()
    return (target / "proposal.md").relative_to(root)


def run(args: argparse.Namespace) -> int:
    try:
        proposal = create((args.root or find_root()).resolve(), args.node, args.name)
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"E {exc}", file=sys.stderr)
        return 1
    print(proposal)
    return 0
