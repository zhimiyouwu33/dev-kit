"""回退的计划部分：找目标发布、算依赖闭包（ADR 0010 第 3、5 条）。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from devkit.core import lockfile
from devkit.core.release import discover_nodes
from devkit.runtime import contracts_check
from devkit.runtime import git_assist_lib as lib

SPLIT = re.compile(r"[,，、;；\s]+")


@dataclass
class Plan:
    node: str
    target: str
    release_tag: str
    lock: lockfile.Lock
    closure: dict[str, str] = field(default_factory=dict)  # 节点 -> 目标发布里的版本


def ver_key(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def show(root: Path, ref: str, path: str) -> str | None:
    r = lib.git("show", f"{ref}:{path}", cwd=root)
    return r.stdout if r.returncode == 0 else None


def find_release(root: Path, node: str, target: str) -> tuple[str, lockfile.Lock] | None:
    """release.lock 里该节点等于目标版本的最近一个 release/v* tag。"""
    tags = lib.git("tag", "--list", "release/v*", cwd=root).stdout.split()
    tags = [t for t in tags if re.fullmatch(r"release/v\d+\.\d+\.\d+", t)]
    for tag in sorted(tags, key=lambda t: ver_key(t[9:]), reverse=True):
        text = show(root, tag, lockfile.LOCK_NAME)
        if text is None:
            continue
        lock = lockfile.parse(text)
        if lock.modules.get(node) == target:
            return tag, lock
    return None


def providers(root: Path, ref: str, contracts: list[str]) -> dict[str, set[str]]:
    """目标发布里：节点 -> 它提供的契约（读契约头部「提供方」）。"""
    out: dict[str, set[str]] = {}
    for name in contracts:
        text = show(root, ref, f"contracts/{name}.md") or ""
        m = re.search(r"^-\s*提供方[：:](.*)$", text, re.M)
        for tok in SPLIT.split(m[1].strip().replace("`", "")) if m else []:
            if tok:
                out.setdefault(tok.strip("/"), set()).add(name)
    return out


def consumers(root: Path) -> dict[str, list[tuple[str, int, int]]]:
    """当前各节点 SPEC 的依赖行。"""
    out: dict[str, list[tuple[str, int, int]]] = {}
    for node in discover_nodes(root):
        spec = root / "modules" / node / "spec" / "SPEC.md"
        if spec.is_file():
            out[node] = contracts_check.parse_deps(spec.read_text(encoding="utf-8"))
    return out


def satisfies(version: str, major: int, minor: int) -> bool:
    v = ver_key(version)
    return v[0] == major and v[1] >= minor


def closure(root: Path, plan: Plan) -> list[str]:
    """填充 plan.closure，返回无法回退的原因（节点不在目标发布里）。"""
    lock = plan.lock
    provided = providers(root, plan.release_tag, sorted(lock.contracts))
    deps = consumers(root)
    chosen = {plan.node}
    errors: list[str] = []
    changed = True
    while changed:
        changed = False
        for node in sorted(chosen):
            for contract in provided.get(node, ()):
                for other, reqs in deps.items():
                    if other in chosen:
                        continue
                    if any(c == contract and not satisfies(lock.contracts[contract], x, y) for c, x, y in reqs):
                        chosen.add(other)
                        changed = True
    for node in sorted(chosen):
        if node in lock.modules:
            plan.closure[node] = lock.modules[node]
        else:
            errors.append(f"节点 {node} 不在 {plan.release_tag} 里，无法回退")
    return errors
