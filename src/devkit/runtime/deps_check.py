#!/usr/bin/env python3
"""依赖必须先登记台账（需求 K10）：清单里的每个直接依赖都要在 docs/tech-stack.md 里是「已采纳」。

不靠 Agent 记得：由提交前检查和 CI 调用。只用标准库。

检查的清单：仓库根和 modules/ 下的 pyproject.toml、package.json。
  D001  依赖没有登记到台账
  D002  依赖已登记，但状态不是「已采纳」
  D003  锁文件与清单不一致（uv.lock、package-lock.json，需求 K11），或带语言的项目缺锁文件
  D004  uv 或 npm 不可用，跳过锁文件检查（警告，不算失败）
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
    from . import envcheck, langinfo
except ImportError:
    import envcheck  # type: ignore[no-redef]
    import langinfo  # type: ignore[no-redef]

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


def internal_names(root: Path) -> set[str]:
    """仓库内各 package.json 的 name：工作区内部包，不需要登记。"""
    names = set()
    for m in manifests(root):
        if m.name == "package.json":
            name = json.loads(m.read_text(encoding="utf-8")).get("name")
            if isinstance(name, str):
                names.add(norm(name))
    return names


def check(root: Path) -> list[str]:
    ledger = read_ledger(root)
    internal = internal_names(root)
    issues = []
    for m in manifests(root):
        deps = python_deps(m) if m.suffix == ".toml" else node_deps(m)
        rel = m.relative_to(root).as_posix()
        for d in deps:
            if norm(d) in internal and m.name == "package.json":
                continue
            status = ledger.get(norm(d))
            if status is None:
                issues.append(f"E D001 {rel}: 依赖 {d} 没有登记到 {LEDGER}。先用 select-tech 选型，经用户确认后登记")
            elif status != "已采纳":
                issues.append(f"E D002 {rel}: 依赖 {d} 在台账里的状态是「{status}」，确认采纳前不得加入清单")
    return issues


def lock_issues(root: Path) -> list[str]:
    """锁文件检查：漂移与（带语言项目的）缺失报 D003，工具不可用打印 D004 警告。"""
    issues = []
    lang = langinfo.manifest_lang(root)
    checks = (
        ("uv.lock", "pyproject.toml", "python", "运行 uv lock", "uv", envcheck.lock_status),
        ("package-lock.json", "package.json", "node", "运行 npm install", "npm", envcheck.npm_lock_status),
    )
    for lock, manifest, name, fix, tool, status in checks:
        if lang == name and (root / manifest).is_file() and not (root / lock).is_file():
            gen = "运行 uv sync 生成锁文件并提交" if name == "python" else "运行 npm install 生成锁文件并提交"
            issues.append(f"E D003 {lock}: 缺少锁文件，{gen}")
            continue
        state, msg = status(root)
        if state == "stale":
            issues.append(f"E D003 {lock}: 锁文件与 {manifest} 不一致，{fix}")
        elif state == "skipped" and f"{tool} 不可用" in msg:
            print(f"W D004 {lock}: {msg}，跳过锁文件检查", file=sys.stderr)
    return issues


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    a = ap.parse_args(argv)
    root = Path(a.root)
    issues = check(root)
    issues += lock_issues(root)
    for i in issues:
        print(i, file=sys.stderr)
    print(f"依赖检查：问题 {len(issues)}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
