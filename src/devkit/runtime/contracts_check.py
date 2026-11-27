#!/usr/bin/env python3
"""契约版本与依赖检查（需求 C5，ADR 0010）。只用标准库。

约定：
- 节点 modules/**/spec/SPEC.md 的「依赖」一节，每行一条：`- 契约 <名> ^X.Y`
  （同一大版本 X 内、版本不低于 X.Y）
- 契约 contracts/<名>.md 头部有 `- 版本：X.Y.Z`，「变更记录」表列为 版本、日期、变更、是否破坏兼容
- 下划线开头的模板文件与模板目录跳过

检查：
  K001  依赖的契约存在，但版本不满足 ^X.Y
  K002  变更记录里某行标「是」，但其版本的大版本号没有比上一行大
  K003  头部版本与变更记录最后一行的版本不一致
  K004  依赖指向不存在的契约
用法：python3 toolkit/scripts/contracts_check.py [--root 路径]
"""

from __future__ import annotations

import argparse
import re
import sys
from itertools import pairwise
from pathlib import Path

VER_RE = re.compile(r"v?(\d+)\.(\d+)\.(\d+)")
HEAD_RE = re.compile(r"^-\s*版本[：:]\s*v?(\d+)\.(\d+)\.(\d+)", re.M)
DEP_RE = re.compile(r"^-\s*契约\s+([\w.-]+)\s+\^(\d+)\.(\d+)\s*$")

Version = tuple[int, int, int]


def parse_contract(text: str) -> tuple[Version | None, list[tuple[Version, bool]]]:
    """返回（头部版本, [(记录版本, 是否破坏兼容)]）。"""
    m = HEAD_RE.search(text)
    head = (int(m[1]), int(m[2]), int(m[3])) if m else None
    rows: list[tuple[Version, bool]] = []
    in_log = False
    for ln in text.splitlines():
        if ln.startswith("## "):
            in_log = ln.strip() == "## 变更记录"
            continue
        if not in_log or not ln.strip().startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        v = VER_RE.fullmatch(cells[0]) if cells else None
        if v and len(cells) >= 4:
            rows.append(((int(v[1]), int(v[2]), int(v[3])), cells[3] == "是"))
    return head, rows


def parse_deps(text: str) -> list[tuple[str, int, int]]:
    out: list[tuple[str, int, int]] = []
    in_sec = False
    # Legacy forms are accepted only when unambiguous; never swallow declared dependencies.
    legacy = re.compile(r"^-\s*requires\s*[：:]\s*([\w.-]+)\s+\^(\d+)\.(\d+)\s*$", re.I)
    for i, original in enumerate(text.splitlines(), 1):
        ln = original.strip()
        if ln.startswith("## "):
            in_sec = ln.strip() == "## 依赖"
            continue
        m = legacy.fullmatch(ln) or (DEP_RE.fullmatch(ln) if in_sec else None)
        if m:
            out.append((m[1], int(m[2]), int(m[3])))
        elif (
            in_sec
            and ln.startswith(("-", "*", "+"))
            and ln not in {"- 无", "- （无）"}
            or in_sec
            and re.match(r"^(?:契[约約](?:\s|$)|requi\w*\s*[：:])", ln, re.I)
            or re.match(r"^[-*+]\s*(?:requi\w*\s*[：:]|契[约約]\s|.*\s\^\d)", ln, re.I)
        ):
            raise ValueError(f"E K005 第 {i} 行依赖不可识别「{ln}」；使用「## 依赖」下的「- 契约 名称 ^X.Y」")
    return out


def fmt(v: Version) -> str:
    return ".".join(map(str, v))


def contract_files(root: Path) -> list[Path]:
    d = root / "contracts"
    return sorted(p for p in d.glob("*.md") if not p.name.startswith("_")) if d.is_dir() else []


def spec_files(root: Path) -> list[Path]:
    d = root / "modules"
    if not d.is_dir():
        return []
    return sorted(
        p
        for p in d.rglob("SPEC.md")
        if p.parent.name == "spec" and not any(x.startswith("_") for x in p.relative_to(root).parts)
    )


def check_contracts(root: Path, versions: dict[str, Version]) -> list[str]:
    issues: list[str] = []
    for p in contract_files(root):
        rel = p.relative_to(root).as_posix()
        head, rows = parse_contract(p.read_text(encoding="utf-8"))
        if head:
            versions[p.stem] = head
        for (prev, _), (cur, breaking) in pairwise(rows):
            if breaking and cur[0] <= prev[0]:
                issues.append(f"E K002 {rel}: {fmt(cur)} 标了破坏兼容，但大版本没有比 {fmt(prev)} 升高")
        if head and rows and rows[-1][0] != head:
            issues.append(f"E K003 {rel}: 头部版本 {fmt(head)} 与变更记录最后一行 {fmt(rows[-1][0])} 不一致")
    return issues


def check_deps(root: Path, versions: dict[str, Version]) -> list[str]:
    issues: list[str] = []
    for p in spec_files(root):
        rel = p.relative_to(root).as_posix()
        try:
            deps = parse_deps(p.read_text(encoding="utf-8"))
        except ValueError as exc:
            issues.append(f"{exc}：{rel}")
            continue
        for name, major, minor in deps:
            if not (root / "contracts" / f"{name}.md").is_file():
                issues.append(f"E K004 {rel}: 依赖的契约 {name} 不存在（contracts/{name}.md）")
                continue
            v = versions.get(name)
            if v is None or v[0] != major or v[1] < minor:
                have = fmt(v) if v else "未标版本"
                issues.append(f"E K001 {rel}: 契约 {name} 当前 {have}，不满足 ^{major}.{minor}")
    return issues


def check(root: Path) -> list[str]:
    versions: dict[str, Version] = {}
    return check_contracts(root, versions) + check_deps(root, versions)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    a = ap.parse_args(argv)
    issues = check(Path(a.root))
    for i in issues:
        print(i, file=sys.stderr)
    print(f"契约检查：问题 {len(issues)}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
