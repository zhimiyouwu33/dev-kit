#!/usr/bin/env python3
"""由 docs/architecture/tree.md 生成节点依赖图 docs/diagrams/containers.mmd，并检查拆分规则。

检查：
  - 依赖指向的节点必须存在
  - 依赖图不得有环
  - 领域节点之间不得直接依赖
  - 外壳节点不得被其他节点依赖（外壳只做输入输出）

用法：
  python3 toolkit/scripts/tree_to_mermaid.py            生成并写入 docs/diagrams/containers.mmd
  python3 toolkit/scripts/tree_to_mermaid.py --check    只检查，不写文件
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path

try:
    from . import treelib
except ImportError:
    import treelib

parse_tree = treelib.parse_tree


def mid(node_id: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]", "_", node_id)


def find_cycle(graph: dict[str, list[str]]) -> list[str] | None:
    color: dict[str, int] = {}
    stack: list[str] = []

    def dfs(u: str) -> list[str] | None:
        color[u] = 1
        stack.append(u)
        for v in graph.get(u, []):
            if color.get(v, 0) == 1:
                return stack[stack.index(v) :] + [v]
            if color.get(v, 0) == 0:
                r = dfs(v)
                if r:
                    return r
        stack.pop()
        color[u] = 2
        return None

    for n in graph:
        if color.get(n, 0) == 0:
            r = dfs(n)
            if r:
                return r
    return None


def public_edges(layout: Path, nodes) -> dict[tuple[str, str], str]:
    """逐边记录项目公开入口；未选择策略时使用 ADR 0002 的默认方向。"""
    if not layout.exists():
        return {}
    data = tomllib.loads(layout.read_text(encoding="utf-8")).get("public_edges", [])
    if not isinstance(data, list):
        raise ValueError("public_edges 需要逐条登记")
    ids = {node.id: node for node in nodes}
    edges = {}
    for entry in data:
        if not isinstance(entry, dict) or set(entry) != {"caller", "provider", "interface"}:
            raise ValueError("公开依赖须列出 caller、provider、interface")
        caller, provider, interface = (entry[key] for key in ("caller", "provider", "interface"))
        if not all(isinstance(v, str) and v.strip() for v in (caller, provider, interface)):
            raise ValueError("公开依赖的调用方、提供方与入口需要明确")
        if caller not in ids or provider not in ids or provider not in ids[caller].deps:
            raise ValueError(f"批准边与拆分树不一致：{caller} → {provider}")
        if (caller, provider) in edges:
            raise ValueError(f"公开依赖重复：{caller} → {provider}")
        edges[caller, provider] = interface
    return edges


def main(argv: list[str] | None = None) -> int:
    default_root = Path(__file__).resolve().parents[2]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(default_root), help="项目根目录；脚本模式默认按脚本位置推断")
    ap.add_argument("--tree", default=None, help="默认 <root>/docs/architecture/tree.md")
    ap.add_argument("--out", default=None, help="默认 <root>/docs/diagrams/containers.mmd")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    tree = Path(a.tree) if a.tree else root / "docs/architecture/tree.md"

    nodes, _ = parse_tree(tree)
    if not nodes:
        print("tree.md 里没有可解析的节点（占位符行会被忽略）", file=sys.stderr)
        return 1
    ids = {n.id: n for n in nodes}
    errors: list[str] = []
    graph: dict[str, list[str]] = {n.id: [] for n in nodes}
    integ_edges: list[tuple[str, str]] = []

    try:
        approved = public_edges(root / "docs/architecture/layout.toml", nodes)
    except (ValueError, OSError) as exc:
        print(f"E {exc}", file=sys.stderr)
        return 1
    for n in nodes:
        if n.all_deps:
            integ_edges += [(n.id, m.id) for m in nodes if m.id != n.id]
            continue
        for d in n.deps:
            if d not in ids:
                errors.append(f"{n.id} 依赖的节点 {d} 不在表中")
                continue
            graph[n.id].append(d)
            if n.type == "领域" and ids[d].type == "领域" and (n.id, d) not in approved:
                errors.append(f"领域之间不得直接依赖：{n.id} → {d}，请改走内核契约或事件")
            if ids[d].type == "外壳":
                errors.append(f"外壳不应被依赖：{n.id} → {d}，外壳只做输入输出")

    cyc = find_cycle(graph)
    if cyc:
        errors.append("依赖图有环：" + " → ".join(cyc))

    if errors:
        for e in errors:
            print(f"E {e}", file=sys.stderr)
        return 1

    lines = [
        "%% 施工节点依赖图。箭头指向提供方，运行架构见项目设计包",
        "%% 由 toolkit/scripts/tree_to_mermaid.py 从 docs/architecture/tree.md 生成，不要手改",
        "flowchart TD",
    ]
    for n in nodes:
        lines.append(f'  {mid(n.id)}["{n.id}"]')
    for n in nodes:
        for d in graph[n.id]:
            lines.append(f"  {mid(n.id)} --> {mid(d)}")
    for src, dst in integ_edges:
        lines.append(f"  {mid(src)} -.验收.-> {mid(dst)}")
    content = "\n".join(lines) + "\n"

    if a.check:
        print(f"检查通过：{len(nodes)} 个节点，{sum(len(v) for v in graph.values())} 条依赖")
        return 0
    out = Path(a.out) if a.out else root / "docs/diagrams/containers.mmd"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(content, encoding="utf-8")
    print(f"已写入 {out}（{len(nodes)} 个节点）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
