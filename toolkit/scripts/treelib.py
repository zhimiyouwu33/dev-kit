"""解析 docs/architecture/tree.md 的节点表。供 tree_to_mermaid.py 和 spawn.py 共用。"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Node:
    id: str
    type: str
    desc: str
    deps: list[str] = field(default_factory=list)
    branch: str = ""
    agent: str = ""
    all_deps: bool = False  # 依赖契约写「全部」，用于集成节点


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_tree(path: Path) -> tuple[list[Node], str]:
    """返回 (节点列表, 状态)。状态取自 `- 状态：` 行，找不到返回空串。"""
    return parse_tree_text(path.read_text(encoding="utf-8"))


def parse_tree_text(text: str) -> tuple[list[Node], str]:
    m = re.search(r"^- 状态：\s*(.+)$", text, re.M)
    status = m.group(1).strip() if m else ""

    nodes: list[Node] = []
    header: list[str] | None = None
    for ln in text.splitlines():
        if not ln.strip().startswith("|"):
            if header and nodes:
                break  # 节点表结束
            continue
        cells = _cells(ln)
        if set("".join(cells)) <= set("-: "):
            continue
        if header is None:
            if "节点" in cells and "类型" in cells:
                header = cells
            continue
        col = {name: i for i, name in enumerate(header)}

        def get(name: str, col=col, cells=cells) -> str:
            i = col.get(name)
            return cells[i].strip("`") if i is not None and i < len(cells) else ""

        nid = get("节点")
        if not nid or "{{" in nid:
            continue
        dep_cell = get("依赖契约")
        n = Node(
            id=nid,
            type=get("类型"),
            desc=get("职责（一句话）") or get("职责"),
            branch=get("分支"),
            agent=get("负责 Agent"),
        )
        if dep_cell.strip() in {"全部", "all"}:
            n.all_deps = True
        else:
            for part in re.split(r"[,，、;；]", dep_cell):
                tok = part.strip().strip("`").split()
                if tok and "{{" not in tok[0]:
                    n.deps.append(tok[0])
        nodes.append(n)
    return nodes, status
