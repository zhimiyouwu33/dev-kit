"""devkit node add：由节点模板新增节点，并登记到拆分树与文档索引。"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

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
SPEC_PLACEHOLDER = "（一句话，只说这个节点负责什么）"


class NodeError(Exception):
    """新增节点的前置条件不满足。"""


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


def render(text: str, path: str, desc: str, now: datetime) -> str:
    """替换节点占位符；其余占位符原样保留。"""
    mid = re.sub(r"[^a-zA-Z0-9]", "_", path)
    text = text.replace("subgraph {{节点名}}", f'subgraph {mid}["{path}"]')
    for key, val in (
        ("{{节点名}}", path),
        ("{{节点路径}}", path),
        ("{{日期时间}}", now.strftime("%Y-%m-%d %H:%M")),
        ("{{日期}}", now.strftime("%Y-%m-%d")),
        ("{{一句话，与 spec/SPEC.md 保持一致}}", desc),
    ):
        text = text.replace(key, val)
    return text


def provided_contracts(root: Path, path: str) -> list[str]:
    """按契约文件名前缀「<节点路径最后一段>-」推断该节点提供的契约（规则同 spawn）。"""
    d = root / "contracts"
    prefix = path.split("/")[-1] + "-"
    if not d.is_dir():
        return []
    return sorted(p.name for p in d.glob("*.md") if not p.name.startswith("_") and p.name.startswith(prefix))


def agents_text(text: str, path: str) -> str:
    """把 AGENTS.md「命令」一节的占位符换成可用命令。"""
    for label, cmd in (
        ("测试", f"python3 toolkit/scripts/run_tests.py -- modules/{path}"),
        ("契约测试", f"python3 toolkit/scripts/run_tests.py -- modules/{path}/tests"),
        ("构建", "无（由语言模板决定）"),
    ):
        text = text.replace(
            f"- {label}：`{{{{填写}}}}`", f"- {label}：`{cmd}`" if label != "构建" else f"- {label}：{cmd}"
        )
    return text


def spec_text(text: str, desc: str, uses: list[tuple[str, str]], provided: list[str]) -> str:
    """把职责、状态、对外接口与依赖行写进 SPEC.md。"""
    text = text.replace("- 状态：草稿 / 已确认", "- 状态：草稿", 1)
    iface = "\n".join(f"- contracts/{n}" for n in provided) or "无"
    text = text.replace("（引用 contracts/ 中的条目，不在此重复定义）", iface, 1)
    if desc:
        text = text.replace(SPEC_PLACEHOLDER, desc, 1)
    if uses:
        lines = "\n".join(f"- 契约 {n} ^{v}" for n, v in uses)
        text = re.sub(
            r"(## 依赖\n.*?)(\n*)(?=\n## |\Z)", lambda m: f"{m.group(1)}\n{lines}\n", text, count=1, flags=re.S
        )
    return text


def build_files(
    src: Path, path: str, desc: str, uses: list[tuple[str, str]], now: datetime, provided: list[str]
) -> dict[str, bytes]:
    """读模板，返回 {相对路径: 内容}。下划线开头的路径本身是模板，原样保留。"""
    out: dict[str, bytes] = {}

    def walk(d: Path, rel: str, verbatim: bool) -> None:
        for item in sorted(d.iterdir()):
            if item.name == "__pycache__":
                continue
            r = f"{rel}{item.name}"
            keep = verbatim or item.name.startswith("_")
            if item.is_dir():
                walk(item, r + "/", keep)
                continue
            data = item.read_bytes()
            if not keep:
                try:
                    text = render(data.decode("utf-8"), path, desc or "（待补充）", now)
                    if r == "spec/SPEC.md":
                        text = spec_text(text, desc, uses, provided)
                    elif r == "AGENTS.md":
                        text = agents_text(text, path)
                    data = text.encode("utf-8")
                except UnicodeDecodeError:
                    pass
            out[r] = data

    walk(src, "", False)
    return out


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


def add_node(root: Path, path: str, node_type: str, deps: list[str], desc: str, uses: list[str], now=None) -> list[str]:
    """新增节点。写文件前先完成全部校验与内容生成；返回检查未通过的项目名。"""
    now = now or datetime.now()
    pairs = validate(root, path, node_type, desc, uses)
    files = build_files(root / "modules/_node-template", path, desc, pairs, now, provided_contracts(root, path))
    region = path.split("/")[0]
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
    for rel, data in files.items():
        dest = root / "modules" / path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
    tree_p.write_text(tree, encoding="utf-8")
    index_p.write_text(index, encoding="utf-8")
    return run_checks(root)


def run_checks(root: Path) -> list[str]:
    """运行 tree 检查与文档检查，返回未通过的检查名。"""
    failed = []
    if tree_to_mermaid.main(["--root", str(root), "--check"]) != 0:
        failed.append("tree 检查")
    if docs_lint.main(["--root", str(root)]) != 0:
        failed.append("文档检查")
    return failed
