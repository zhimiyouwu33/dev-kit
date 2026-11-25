#!/usr/bin/env python3
"""依赖必须先登记台账（需求 K10）：清单里的每个直接依赖都要在 docs/tech-stack.md 里是「已采纳」。

不靠 Agent 记得：由提交前检查和 CI 调用。只用标准库。

检查的清单：仓库根和 modules/ 下的 pyproject.toml、package.json。
  D001  依赖没有登记到台账
  D002  依赖已登记，但状态不是「已采纳」
  D003  uv.lock 与 pyproject.toml 不一致（需求 K11）
  D004  uv 不可用，跳过锁文件检查（警告，不算失败）
用法：python3 toolkit/scripts/deps_check.py [--root 路径]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

try:
    from . import envcheck
except ImportError:
    import envcheck  # type: ignore[no-redef]

LEDGER = "docs/tech-stack.md"
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__"}
REQ_NAME_RE = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
NPM_GROUPS = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")


def norm(name: str) -> str:
    """包名归一：大小写与 `-_.` 不敏感（PEP 503 的规则，npm 包名也适用）。"""
    return re.sub(r"[-_.]+", "-", name).lower()


def read_ledger(root: Path) -> dict[str, str]:
    """返回 {归一化包名: 状态}，取自台账「已选型」表的「选择」与「状态」两列。"""
    path = root / LEDGER
    if not path.exists():
        return {}
    out: dict[str, str] = {}
    header: list[str] | None = None
    in_section = False
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.startswith("## "):
            in_section = ln.strip() == "## 已选型"
            header = None
            continue
        if not in_section or not ln.strip().startswith("|"):
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if set("".join(cells)) <= set("-: "):
            continue
        if header is None:
            header = cells
            continue
        col = {h: i for i, h in enumerate(header)}
        if "选择" not in col or "状态" not in col or len(cells) < len(header):
            continue
        choice, status = cells[col["选择"]], cells[col["状态"]]
        names = re.findall(r"`([^`]+)`", choice) or [choice]
        for n in names:
            if n and "{{" not in n:
                out[norm(n)] = status
    return out


def python_deps(path: Path) -> list[str]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    reqs = list(data.get("project", {}).get("dependencies", []))
    for group in data.get("project", {}).get("optional-dependencies", {}).values():
        reqs += group
    for group in data.get("dependency-groups", {}).values():
        reqs += [r for r in group if isinstance(r, str)]  # 跳过 {include-group = ...}
    reqs += data.get("build-system", {}).get("requires", [])
    return [m.group(1) for r in reqs if (m := REQ_NAME_RE.match(r))]


def node_deps(path: Path) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [name for g in NPM_GROUPS for name in data.get(g, {})]


def manifests(root: Path):
    for name in ("pyproject.toml", "package.json"):
        if (root / name).is_file():
            yield root / name
    mods = root / "modules"
    if mods.is_dir():
        for p in sorted(mods.rglob("*")):
            if (
                p.name in ("pyproject.toml", "package.json")
                and not (SKIP_DIRS & set(p.parts))
                and not any(part.startswith("_") for part in p.relative_to(root).parts)
            ):
                yield p


def check(root: Path) -> list[str]:
    ledger = read_ledger(root)
    issues = []
    for m in manifests(root):
        deps = python_deps(m) if m.suffix == ".toml" else node_deps(m)
        rel = m.relative_to(root).as_posix()
        for d in deps:
            status = ledger.get(norm(d))
            if status is None:
                issues.append(f"E D001 {rel}: 依赖 {d} 没有登记到 {LEDGER}。先用 select-tech 选型，经用户确认后登记")
            elif status != "已采纳":
                issues.append(f"E D002 {rel}: 依赖 {d} 在台账里的状态是「{status}」，确认采纳前不得加入清单")
    return issues


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    a = ap.parse_args(argv)
    root = Path(a.root)
    issues = check(root)
    state, msg = envcheck.lock_status(root)
    if state == "stale":
        issues.append("E D003 uv.lock: 锁文件与 pyproject.toml 不一致，运行 uv lock")
    elif state == "skipped" and "uv 不可用" in msg:
        print(f"W D004 uv.lock: {msg}，跳过锁文件检查", file=sys.stderr)
    for i in issues:
        print(i, file=sys.stderr)
    print(f"依赖检查：问题 {len(issues)}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
