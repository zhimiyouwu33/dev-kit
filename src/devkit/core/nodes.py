"""devkit node add：由节点模板新增节点，并登记到拆分树与文档索引。"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from devkit.core import manifest, registrars
from devkit.core.node_files import build_files, node_names, provided_contracts
from devkit.core.registrars import NodeError
from devkit.runtime import docs_lint, tree_to_mermaid

TYPES = ("内核", "领域", "外壳", "横切", "集成")
SEGMENT = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
# 类型 -> 路径规则（取自 docs/NAMING.md 与拆分技能的节点类型表）
PATH_RULES = {
    "内核": rf"kernel(?:/{SEGMENT})*",
    "领域": rf"domains(?:/{SEGMENT})+",
    "外壳": rf"shells(?:/{SEGMENT})+",
    "横切": rf"platform(?:/{SEGMENT})*",
    "集成": rf"integration(?:/{SEGMENT})*",
}
PATH_HINT = {
    "内核": "kernel",
    "领域": "domains/<名称>",
    "外壳": "shells/<名称>",
    "横切": "platform",
    "集成": "integration",
}
USES_RE = re.compile(r"^([a-z][a-z0-9]*(?:-[a-z0-9]+)*)\^(\d+\.\d+)$")
TREE = "docs/architecture/tree.md"
INDEX = "docs/INDEX.md"


@dataclass
class AddResult:
    failed: list[str] = field(default_factory=list)  # 未通过的检查
    notes: list[str] = field(default_factory=list)  # 登记后处理的提示行


def validate(root: Path, path: str, node_type: str, desc: str, uses: list[str]) -> list[tuple[str, str]]:
    """校验全部输入，返回解析后的 (契约名, 版本) 列表；不合法抛 NodeError。"""
    if node_type not in TYPES:
        raise NodeError(f"类型必须是 {'、'.join(TYPES)} 之一，收到 {node_type}")
    if not re.fullmatch(PATH_RULES[node_type], path):
        raise NodeError(
            f"节点路径 {path} 不合法：{node_type}节点应为 {PATH_HINT[node_type]}，"
            "各段为小写字母、数字、短横线，且以字母开头（见 docs/NAMING.md）"
        )
    if (root / "modules" / path).exists():
        raise NodeError(f"目录 modules/{path} 已存在")
    if not (root / "modules/_node-template").is_dir():
        raise NodeError("找不到 modules/_node-template")
    if re.search(r"[|\n\r]", desc):
        raise NodeError("--desc 不能含竖线或换行")
    pairs = []
    for u in uses:
        m = USES_RE.match(u)
        if not m:
            raise NodeError(f"--uses 格式应为 契约名^X.Y（如 todo-service^0.2），收到 {u}")
        pairs.append((m.group(1), m.group(2)))
    return pairs


def _table_span(lines: list[str], header_key: str) -> tuple[int, int, int]:
    """找含 header_key 的表头行，返回 (表头行号, 首个数据行号, 末行后一行号)。找不到抛 NodeError。"""
    for i in range(len(lines)):
        if lines[i].lstrip().startswith("|") and header_key in lines[i]:
            end = i + 2
            while end < len(lines) and lines[end].lstrip().startswith("|"):
                end += 1
            return i, i + 2, end
    raise NodeError(f"找不到含「{header_key}」的表格")


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def add_row(text: str, header_key: str, row: dict[str, str], replace_type: str = "") -> str:
    """在表格末尾追加一行。以下两种行被新行原位替换：首列同名、其余描述列为空的模板预置行（如模板拆分树里的
    kernel、shells/cli）；含 {{ 的同类占位行。首列同名且已有内容的行视为重复，抛 NodeError。"""
    lines = text.split("\n")
    head, first, end = _table_span(lines, header_key)
    cols = _cells(lines[head])
    new = re.sub(r" {2,}\|", " |", "| " + " | ".join(row.get(c, "") for c in cols) + " |")
    key = row.get(cols[0], "")
    for i in range(first, end):
        cells = _cells(lines[i])
        if cells[0] == key:
            filled = [
                c for c, name in zip(cells, cols, strict=False) if name.startswith("职责") and c
            ]  # 行可能比表头短
            if filled:
                raise NodeError(f"{header_key}表里已有 {key}，不能重复添加")
            lines[i] = new
            return "\n".join(lines)
    for i in range(first, end):
        cells = _cells(lines[i])
        if "{{" in cells[0] and (not replace_type or replace_type in cells):
            lines[i] = new
            return "\n".join(lines)
    lines.insert(end, new)
    return "\n".join(lines)


def _options(root: Path) -> dict:
    p = root / manifest.MANIFEST
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    opts = data.get("options") if isinstance(data, dict) else None
    return opts if isinstance(opts, dict) else {}


def parent_node(root: Path, path: str) -> str | None:
    """最近的已有父节点路径（其目录下有 INDEX.md）；没有返回 None。"""
    parts = path.split("/")
    for i in range(len(parts) - 1, 0, -1):
        cand = "/".join(parts[:i])
        if (root / "modules" / cand / "INDEX.md").is_file():
            return cand
    return None


def add_node(root: Path, path: str, node_type: str, deps: list[str], desc: str, uses: list[str], now=None) -> AddResult:
    """新增节点。写文件前先完成全部校验、内容生成与登记计划；任何一步失败都不写文件。"""
    now = now or datetime.now()
    pairs = validate(root, path, node_type, desc, uses)
    opts = _options(root)
    lang = opts.get("lang")
    names = node_names(path, opts.get("slug"))
    if lang and names is None:
        raise NodeError(f"清单记录了语言 {lang}，但缺少项目标识 slug；检查 .devkit/manifest.json")
    files = build_files(root / "modules/_node-template", path, desc, pairs, now, provided_contracts(root, path), names)
    registrar = registrars.REGISTRARS.get(lang) if lang else None
    reg_files = registrar.plan(root, names) if registrar else {}
    region = path.split("/")[0]
    if (root / "docs/architecture/ownership.toml").is_file():
        region = path.replace("/", "-")
    branch = "main" if node_type == "集成" else f"integ/{region}"
    tree_p, index_p = root / TREE, root / INDEX
    tree = add_row(
        tree_p.read_text(encoding="utf-8"),
        "节点",
        {
            "节点": path,
            "类型": node_type,
            "职责（一句话）": desc,
            "依赖契约": "、".join(deps),
            "分支": branch,
        },
        replace_type=node_type,
    )
    index = add_row(
        index_p.read_text(encoding="utf-8"),
        "入口索引",
        {"节点": path, "入口索引": f"modules/{path}/INDEX.md", "负责分支": branch},
    )
    parent = parent_node(root, path)
    parent_index = None
    if parent:  # 子节点登记进父节点索引（docs_lint I004）
        p_idx = root / "modules" / parent / "INDEX.md"
        child = path[len(parent) + 1 :]
        row = {"路径": f"{child}/INDEX.md", "一句话": f"子节点 {path} 的文档索引", "何时读": "需要了解子节点时"}
        row.update({"状态": "有效", "更新": now.strftime("%Y-%m-%d")})
        parent_index = (p_idx, add_row(p_idx.read_text(encoding="utf-8"), "路径", row))
    for rel, data in files.items():
        dest = root / "modules" / path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    for rel, text in reg_files.items():
        (root / rel).write_text(text, encoding="utf-8")
    tree_p.write_text(tree, encoding="utf-8")
    index_p.write_text(index, encoding="utf-8")
    if parent_index:
        parent_index[0].write_text(parent_index[1], encoding="utf-8")
    notes = registrar.post(root) if registrar else []
    return AddResult(run_checks(root), notes)


def run_checks(root: Path) -> list[str]:
    """运行 tree 检查与文档检查，返回未通过的检查名。"""
    failed = []
    if tree_to_mermaid.main(["--root", str(root), "--check"]) != 0:
        failed.append("tree 检查")
    if docs_lint.main(["--root", str(root)]) != 0:
        failed.append("文档检查")
    return failed
