"""模板复制：与语言无关的底座，加可选的语言叠加层（ADR 0021）。"""

from __future__ import annotations

import re
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path

LANG_ROOT = resources.files("devkit") / "templates" / "lang"
BASE_ROOT = resources.files("devkit") / "templates" / "project"
OVERRIDABLE = ("AGENTS.md", "docs/tech-stack.md", ".gitignore", "README.md")
SLUG_RE = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")


class TemplateError(Exception):
    """模板叠加不合法。"""


def available_langs(lang_root: Traversable | None = None) -> list[str]:
    """语言叠加层目录名（排序；忽略下划线开头与非目录）。"""
    root = lang_root if lang_root is not None else LANG_ROOT
    if not root.is_dir():
        return []
    return sorted(i.name for i in root.iterdir() if i.is_dir() and not i.name.startswith("_"))


def valid_slug(s: str) -> bool:
    return SLUG_RE.fullmatch(s) is not None


def slug_from(name: str) -> str | None:
    """从目录名推项目标识；推不出返回 None。"""
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s if valid_slug(s) else None


def render(text: str, name: str, today: str, slug: str | None = None) -> str:
    """替换项目名、日期与（有 slug 时）项目标识占位符，其余占位符原样保留。"""
    text = text.replace("{{项目名}}", name).replace("{{日期}}", today).replace("{{YYYY-MM-DD}}", today)
    if slug is not None:
        text = text.replace("{{项目标识}}", slug).replace("{{项目包名}}", slug.replace("-", "_"))
    return text


def _copy_tree(
    src: Traversable,
    dest: Path,
    name: str,
    today: str,
    verbatim: bool = False,
    slug: str | None = None,
    guard: tuple[str, set[str]] | None = None,
) -> int:
    """递归复制模板。下划线开头的路径（如 modules/_node-template）本身是模板，原样复制，不替换占位符。
    guard=(相对前缀, 底座已有路径)：叠加时覆盖底座文件只允许 OVERRIDABLE。"""
    count = 0
    dest.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.name == "__pycache__":
            continue
        keep = verbatim or is_template_name(item.name)
        rel = f"{guard[0]}{item.name}" if guard else ""
        if item.is_dir():
            sub = (rel + "/", guard[1]) if guard else None
            count += _copy_tree(item, dest / item.name, name, today, keep, slug, sub)
            continue
        if guard and rel in guard[1] and rel not in OVERRIDABLE:
            raise TemplateError(f"语言叠加层不能覆盖底座文件 {rel}（只允许 {'、'.join(OVERRIDABLE)}）")
        data = item.read_bytes()
        if not keep:
            try:
                data = render(data.decode("utf-8"), name, today, slug).encode("utf-8")
            except UnicodeDecodeError:
                pass
        (dest / item.name).write_bytes(data)
        count += 1
    return count


def is_template_name(name: str) -> bool:
    """下划线开头（不含 __init__.py 这类双下划线）的路径本身是模板，原样复制。"""
    return name.startswith("_") and not name.startswith("__")


def _rels(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def materialize(
    dest: Path,
    name: str,
    today: str,
    lang: str | None = None,
    slug: str | None = None,
    *,
    base: Traversable | None = None,
    lang_root: Traversable | None = None,
) -> None:
    """复制底座，lang 不为 None 时再叠加 lang_root/<lang>/。"""
    _copy_tree(base if base is not None else BASE_ROOT, dest, name, today, slug=slug if lang else None)
    if lang is not None:
        overlay = (lang_root if lang_root is not None else LANG_ROOT) / lang
        if not overlay.is_dir():
            raise TemplateError(f"找不到语言叠加层 {lang}")
        _copy_tree(overlay, dest, name, today, slug=slug, guard=("", _rels(dest)))
    for hook in sorted((dest / "githooks").glob("*")):  # 所有 git 钩子都要可执行，否则 git 会跳过
        if hook.is_file():
            hook.chmod(0o755)
