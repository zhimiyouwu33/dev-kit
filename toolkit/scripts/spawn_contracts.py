"""Resolve contract links against the dispatched Git commit."""

import re
import subprocess
from pathlib import Path

try:
    from . import contracts_check
except ImportError:
    import contracts_check


def git(*args: str, cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=check)


def related_contracts(top: Path, revision: str, node, nodes, spec: str) -> tuple[list[str], list[str]]:
    paths = git("ls-tree", "--name-only", revision + ":contracts", cwd=top, check=False).stdout.splitlines()
    names = sorted(p for p in paths if p.endswith(".md") and not p.startswith("_"))
    # 显式提供方优先，旧契约仅在末段名称唯一时按前缀推断。
    by_provider: dict[str, set[str]] = {}
    for name in names:
        body = git("show", f"{revision}:contracts/{name}", cwd=top).stdout
        owner = re.search(r"^- 提供方[：:][ \t]*`?([\w/-]+)", body, re.M)
        if owner:
            by_provider.setdefault(owner[1], set()).add(name)
        else:
            matches = [n.id for n in nodes if name.startswith(n.id.split("/")[-1] + "-")]
            if len(matches) == 1:
                by_provider.setdefault(matches[0], set()).add(name)
    provided = by_provider.get(node.id, set())
    explicit = {f"{name}.md" for name, _, _ in contracts_check.parse_deps(spec)}
    if node.all_deps:
        consumed = set(names) - provided
    elif explicit:
        consumed = explicit
    else:
        consumed = {name for dep in node.deps for name in by_provider.get(dep, ())} - provided
    return sorted(provided), sorted(consumed)
