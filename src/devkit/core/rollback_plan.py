"""回退的计划部分：找目标发布、算依赖闭包（ADR 0010 第 3、5 条）。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from devkit.core import lockfile
from devkit.core.release import discover_nodes
from devkit.runtime import contracts_check, ownership
from devkit.runtime import git_assist_lib as lib

SPLIT = re.compile(r"[,，、;；\s]+")


@dataclass
class Plan:
    node: str
    target: str
    release_tag: str
    lock: lockfile.Lock
    closure: dict[str, str] = field(default_factory=dict)  # 节点 -> 目标发布里的版本
    sources: dict[str, str] = field(default_factory=dict)  # 要恢复或移除的实际路径 -> 来源提交
    ownership_text: str | None = None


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
            try:
                out[node] = contracts_check.parse_deps(spec.read_text(encoding="utf-8"))
            except ValueError as exc:
                raise ValueError(f"{spec.relative_to(root)}：{exc}") from exc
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


def bind_paths(root: Path, plan: Plan) -> None:
    """冻结节点 tag，核对历史内容及当前归属；回退选定闭包的旧、新路径。"""
    current = ownership.load(root, "HEAD")
    historic = ownership.load(root, plan.release_tag)
    if (current is None) != (historic is None):
        raise ValueError("跨存量映射启用点回退需要先确认路径迁移")
    updated = dict(current or {})
    for node, version in plan.closure.items():
        rev = ownership.commit(root, f"refs/tags/{node}/v{version}")
        if current is None:
            plan.sources[f"modules/{node}"] = rev
            continue
        old = ownership.roots(historic, node)
        new = ownership.roots(current, node)
        if set(old) != set(ownership.roots(ownership.load(root, rev), node)):
            raise ValueError(f"{node} 的节点标签与目标发布登记的写域不符")
        if lib.git("--literal-pathspecs", "diff", "--quiet", rev, plan.release_tag, "--", *old, cwd=root).returncode:
            raise ValueError(f"{node} 的节点标签与目标发布的路径内容不符")
        if historic is not None:
            updated[node] = historic[node]
        paths = sorted(set(old) | set(new))
        previous = set(ownership.present(root, rev, paths))
        present = set(ownership.present(root, "HEAD", paths))
        for path in previous | present:
            if path not in new and path in present:
                raise ValueError(f"旧路径 {path} 现存其他内容，回退前需要裁决")
            if path not in old and path in previous:
                raise ValueError(f"目标发布时 {path} 不属于 {node}，需要单独裁决迁移")
            if any(ownership.under(path, other) or ownership.under(other, path) for other in plan.sources):
                raise ValueError(f"回退闭包路径交叠：{path}")
            plan.sources[path] = rev
    if current is not None and current != updated:
        plan.ownership_text = ownership.render(updated)
