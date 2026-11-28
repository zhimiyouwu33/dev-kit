#!/usr/bin/env python3
"""项目语言与 Node 测试文件的发现（ADR 0020、0021）。只用标准库。

被 run_tests.py、deps_check.py 导入；不单独运行。
"""

from __future__ import annotations

import json
from pathlib import Path

TEST_SUFFIXES = (".test.ts", ".test.js", ".test.mjs")


def _load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def manifest_lang(root: Path) -> str | None:
    """清单 options.lang 的值；没有清单或没有记录返回 None。"""
    options = _load(Path(root) / ".devkit" / "manifest.json").get("options")
    lang = options.get("lang") if isinstance(options, dict) else None
    return lang if isinstance(lang, str) and lang else None


def project_lang(root: Path) -> str | None:
    """ "python" | "node" | None：先看清单，再按根目录文件推断。"""
    root = Path(root)
    lang = manifest_lang(root)
    if lang in ("python", "node"):
        return lang
    if lang:
        return None
    if (root / "pyproject.toml").is_file():
        return "python"
    if (root / "package.json").is_file():
        return "node"
    return None


def node_workspaces(root: Path) -> list[str]:
    """根 package.json 的 workspaces 列表（数组或 {packages: [...]} 两种写法）。"""
    ws = _load(Path(root) / "package.json").get("workspaces", [])
    if isinstance(ws, dict):
        ws = ws.get("packages", [])
    return [w for w in ws if isinstance(w, str)] if isinstance(ws, list) else []


def _skipped(rel_parts: tuple[str, ...]) -> bool:
    return any(p == "node_modules" or p.startswith(("_", ".")) for p in rel_parts)


def node_test_files(root: Path, dirs: list[str]) -> list[str]:
    """在 dirs 下找 *.test.ts/js/mjs，跳过 node_modules 与下划线、点开头的目录；去重排序。"""
    root = Path(root).resolve()
    found: set[str] = set()
    bases = [b for d in dirs for b in (sorted(root.glob(d)) if "*" in d else [root / d])]
    for base in bases:
        base = base.resolve()
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or not p.name.endswith(TEST_SUFFIXES):
                continue
            if _skipped(p.relative_to(base).parts[:-1]):
                continue
            try:
                found.add(p.relative_to(root).as_posix())
            except ValueError:
                continue
    return sorted(found)


def node_test_filter(options: str, selection_flags: set[str]) -> bool:
    """Read the double-quoted words supported by NODE_OPTIONS; Node accepts underscore aliases."""
    words, word = [], []
    quoted = escaped = False
    for char in options:
        if escaped:
            word.append(char)
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif char == " " and not quoted:
            words.append("".join(word))
            word.clear()
        else:
            word.append(char)
    words.append("".join(word))
    filters = selection_flags | {"--test-rerun-failures"}
    return any(w.partition("=")[0].replace("_", "-") in filters for w in words)
