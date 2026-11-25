#!/usr/bin/env python3
"""提交前拦截未处理的升级产物（ADR 0017）：暂存区里的 *.new、*.merge 文件，以及冲突标记。

冲突标记：以 "<<<<<<< " 或 ">>>>>>> " 开头的行，或单独成行的 "=======" 。只用标准库。
用法：python3 toolkit/scripts/conflict_check.py [--root 路径]
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

SUFFIXES = (".new", ".merge")
OPEN, CLOSE, MID = "<<<<<<< ", ">>>>>>> ", "======="


def _git(root: Path, *args: str) -> bytes:
    r = subprocess.run(["git", *args], cwd=root, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip() or "git 执行失败")
    return r.stdout


def staged_files(root: Path) -> list[str]:
    out = _git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    return [p for p in out.decode("utf-8", "replace").split("\0") if p]


def marker_lines(text: str) -> list[int]:
    """冲突标记所在的行号（从 1 起）。"""
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        if line.startswith((OPEN, CLOSE)) or line.rstrip() == MID:
            hits.append(i)
    return hits


def check(root: Path) -> list[str]:
    problems = []
    for rel in staged_files(root):
        if rel.endswith(SUFFIXES):
            problems.append(f"{rel}：升级遗留的 .new/.merge 文件，处理后删除再提交")
        text = _git(root, "show", f":{rel}").decode("utf-8", "replace")
        lines = marker_lines(text)
        if lines:
            problems.append(f"{rel}：含冲突标记（第 {', '.join(map(str, lines[:5]))} 行）")
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="项目根目录")
    a = ap.parse_args(argv)
    try:
        problems = check(a.root.resolve())
    except RuntimeError as e:
        print(f"E conflict_check：{e}", file=sys.stderr)
        return 1
    for p in problems:
        print(f"E {p}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
