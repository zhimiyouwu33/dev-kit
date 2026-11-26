"""按固定 Git 对象核对存量项目的节点写域。仅使用标准库。"""

from __future__ import annotations

import json
import os
import posixpath
import re
import subprocess
import tomllib
from pathlib import Path, PurePosixPath, PureWindowsPath

try:
    from .treelib import parse_tree_text
except ImportError:
    from treelib import parse_tree_text

CONFIG = "docs/architecture/ownership.toml"
RESERVED = {
    "modules",
    "contracts",
    "docs",
    "toolkit",
    "githooks",
    "memory",
    "AGENTS.md",
    "CLAUDE.md",
    "release.lock",
    "CHANGELOG.md",
}


def _git(root: Path, *args: str) -> bytes:
    proc = subprocess.run(["git", "--literal-pathspecs", *args], cwd=root, capture_output=True)
    if proc.returncode:
        raise ValueError(f"Git 无法核对 {args[0]}：{os.fsdecode(proc.stderr).strip()}")
    return proc.stdout


def commit(root: Path, revision: str) -> str:
    return _git(root, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip()


def under(path: str, prefix: str) -> bool:
    return path == prefix or path.startswith(prefix + "/")


def roots(mapping: dict[str, list[str]] | None, node: str) -> list[str]:
    if mapping is not None and node not in mapping:
        raise ValueError(f"节点 {node} 没有已登记写域")
    return [f"modules/{node}", *(mapping[node] if mapping is not None else [])]


def validate(mapping: dict[str, list[str]]) -> None:
    seen = set()
    branches = [node.replace("/", "-") for node in mapping]
    if len(set(branches)) != len(branches):
        raise ValueError("节点分支名发生碰撞，请调整逻辑节点名")
    for node, bound in mapping.items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*(/[a-z0-9][a-z0-9_-]*)*", node) or node.split("/")[0] == "integration":
            raise ValueError(f"非法节点名：{node}")
        if not isinstance(bound, list):
            raise ValueError(f"{node} 的 paths 必须是路径列表")
        for item in bound:
            if not isinstance(item, str) or not item:
                raise ValueError("写域必须是非空相对路径")
            p = PurePosixPath(item)
            if (
                p.is_absolute()
                or not p.parts
                or str(p) != item
                or p.parts[0].casefold() in {s.casefold() for s in RESERVED}
                or any(part.startswith(".") for part in p.parts)
                or "\\" in item
                or any(ord(c) < 32 for c in item)
            ):
                raise ValueError(f"不允许的写域：{item}")
        for path in roots(mapping, node):
            folded = path.casefold()
            if any(under(folded, other) or under(other, folded) for other in seen):
                raise ValueError(f"写域重叠：{path}")
            seen.add(folded)


def _entries(root: Path, revision: str, paths: list[str]) -> dict[str, bytes]:
    requested = set(paths)
    data = _git(root, "ls-tree", "-t", "-z", revision, "--", *paths)
    found = {}
    for line in data.split(b"\0"):
        if line:
            info, raw_name = line.split(b"\t", 1)
            name = os.fsdecode(raw_name)
            if name in requested:
                found[name] = info.split(b" ", 1)[0]
    return found


def load(root: Path, revision: str) -> dict[str, list[str]] | None:
    revision = commit(root, revision)
    entry = _entries(root, revision, [CONFIG]).get(CONFIG)
    if entry is None:
        return None
    if entry not in {b"100644", b"100755"}:
        raise ValueError(f"{CONFIG} 必须是普通文件")
    doc = tomllib.loads(_git(root, "show", f"{revision}:{CONFIG}").decode())
    if set(doc) != {"nodes"} or not isinstance(doc["nodes"], dict) or not doc["nodes"]:
        raise ValueError(f"{CONFIG} 缺少 nodes 表或含未知字段")
    mapping = {}
    for node, value in doc["nodes"].items():
        if not isinstance(value, dict) or set(value) != {"paths"}:
            raise ValueError(f"{node} 必须声明 paths")
        mapping[node] = value["paths"]
    validate(mapping)
    prefixes = {
        str(part)
        for n in mapping
        for path in roots(mapping, n)
        for part in (PurePosixPath(path), *PurePosixPath(path).parents)
        if str(part) != "."
    }
    if any(mode in {b"120000", b"160000"} for mode in _entries(root, revision, sorted(prefixes)).values()):
        raise ValueError("写域包含符号链接或子模块入口")
    tree = "docs/architecture/tree.md"
    if tree in _entries(root, revision, [tree]):
        nodes, _ = parse_tree_text(_git(root, "show", f"{revision}:{tree}").decode())
        ids = {n.id for n in nodes}
        for node in mapping:
            if ids and node not in ids:
                raise ValueError(f"写域节点没有登记到拆分树：{node}")
            if any(child.startswith(node + "/") for child in ids):
                raise ValueError(f"父节点 {node} 的默认写域包含子节点，请拆分写权")
    return mapping


def render(mapping: dict[str, list[str]]) -> str:
    validate(mapping)
    return "\n".join(
        f"[nodes.{json.dumps(n)}]\npaths = {json.dumps(paths, ensure_ascii=False)}\n"
        for n, paths in sorted(mapping.items())
    )


def diff_paths(root: Path, before: str, after: str) -> list[str]:
    data = _git(root, "diff", "--no-renames", "--name-only", "-z", before, after, "--")
    return [os.fsdecode(p) for p in data.split(b"\0") if p]


def check_paths(allowed: list[str], paths: list[str]) -> None:
    for path in paths:
        if not any(under(path, prefix) for prefix in allowed):
            raise ValueError(f"节点写域之外有改动：{path}")


def check_delta(root: Path, base: str, tip: str, node: str) -> None:
    base, tip = commit(root, base), commit(root, tip)
    mapping = load(root, base)
    if mapping is None:
        raise ValueError("基点没有存量节点写域")
    allowed = roots(mapping, node)
    check_existing_links(root, base, allowed)
    check_tree(root, base, tip, allowed)


def check_tree(root: Path, base: str, tip: str, allowed: list[str]) -> None:
    paths = diff_paths(root, base, tip)
    check_paths(allowed, paths)
    for ref in (base, tip):
        for start in range(0, len(paths), 250):
            entries = _entries(root, ref, paths[start : start + 250])
            if any(mode in {b"120000", b"160000"} for mode in entries.values()):
                raise ValueError("变更的节点路径包含符号链接或子模块")


def feature_base(root: Path, region: str, feature: str) -> str:
    return _git(root, "merge-base", region, feature).decode().strip()


def check_existing_links(root: Path, revision: str, allowed: list[str]) -> None:
    """派发前检查既有链接。只允许前导 ..，避免先经过另一链接再折返时误判目的地。"""
    entries = _git(root, "ls-tree", "-rz", revision, "--", *allowed)
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        info, raw_path = entry.split(b"\t", 1)
        path = os.fsdecode(raw_path)
        if info.startswith(b"160000 "):
            raise ValueError(f"写域包含子模块：{path}")
        if not info.startswith(b"120000 "):
            continue
        target = os.fsdecode(_git(root, "cat-file", "blob", info.split()[-1].decode()))
        parts = list(PurePosixPath(target).parts)
        while parts and parts[0] == "..":
            parts.pop(0)
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
        if (
            PureWindowsPath(target).drive
            or "\\" in target
            or ".." in parts
            or not any(under(resolved, p) for p in allowed)
        ):
            raise ValueError(f"写域内既有符号链接可能越界：{path}")


def spawn_scope(
    root: Path, base: str, revision: str, node: str, tree_status: str
) -> tuple[list[str] | None, list[str]]:
    """存量派发必须同时绑定写域、已确认拆分树及该提交的运行回执。"""
    mapping = load(root, revision)
    if revision != commit(root, base) and load(root, base) != mapping:
        raise ValueError("区域分支与派发基线的节点写域不一致")
    if mapping is None:
        return None, [f"modules/{node}"]
    if tree_status != "已确认":
        raise ValueError("存量项目的拆分树尚未确认")
    try:
        from .brownfield_gate import check_baseline
    except ImportError:
        from brownfield_gate import check_baseline
    problem = check_baseline(root, revision)
    if problem:
        raise ValueError(problem)
    allowed = roots(mapping, node)
    check_existing_links(root, revision, allowed)
    return allowed, test_scopes(root, revision, mapping, node)


def present(root: Path, revision: str, paths: list[str]) -> list[str]:
    return sorted(_entries(root, revision, paths))


def test_scopes(root: Path, revision: str, mapping: dict[str, list[str]], node: str) -> list[str]:
    """节点目录及绑定的现存测试目录/文件。"""
    paths = [p for p in mapping[node] if any(t in {"test", "tests"} for t in PurePosixPath(p).parts)]
    return [f"modules/{node}", *(present(root, revision, paths) if paths else [])]


def region(root: Path, node: str, base: str | None = None) -> str:
    """存量节点独享认可分支，原模板沿用按顶级目录分组的分支。"""
    dedicated = "integ/" + node.replace("/", "-")
    if base is None:
        probe = subprocess.run(["git", "show-ref", "--verify", "--quiet", "refs/heads/" + dedicated], cwd=root)
        if probe.returncode == 0 and CONFIG in _entries(root, dedicated, [CONFIG]):
            return dedicated
    elif CONFIG in _entries(root, commit(root, base), [CONFIG]):
        return dedicated
    return "integ/" + node.split("/")[0]
