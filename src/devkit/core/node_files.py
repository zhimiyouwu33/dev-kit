"""节点文件生成：读 modules/_node-template，渲染占位符（devkit node add 用）。"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

from devkit.core.registrars import NodeError, NodeNames
from devkit.core.templates import is_template_name

SPEC_PLACEHOLDER = "（一句话，只说这个节点负责什么）"


NAME_KEYS = ("{{节点模块名}}", "{{节点包名}}")


def node_names(path: str, slug: str | None) -> NodeNames | None:
    """由节点路径与项目标识得出模块名与包名；没有 slug 返回 None。"""
    if slug is None:
        return None
    flat = re.sub(r"[/-]", "_", path)
    return NodeNames(path, f"{slug.replace('-', '_')}_{flat}", f"@{slug}/{path.replace('/', '-')}")


def render_names(text: str, names: NodeNames | None) -> str:
    """替换 {{节点模块名}}、{{节点包名}}；没有项目标识而模板里出现时报 NodeError。"""
    if names is None:
        if any(k in text for k in NAME_KEYS):
            raise NodeError("模板用到了 {{节点模块名}} 或 {{节点包名}}，但项目清单没有 slug（不带语言的项目不能用）")
        return text
    return text.replace("{{节点模块名}}", names.module).replace("{{节点包名}}", names.package)


def render(text: str, path: str, desc: str, now: datetime, names: NodeNames | None = None) -> str:
    """替换节点占位符；其余占位符原样保留。"""
    text = render_names(text, names)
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
    src: Path,
    path: str,
    desc: str,
    uses: list[tuple[str, str]],
    now: datetime,
    provided: list[str],
    names: NodeNames | None = None,
) -> dict[str, bytes]:
    """读模板，返回 {相对路径: 内容}。下划线开头的路径本身是模板，原样保留。"""
    out: dict[str, bytes] = {}

    def walk(d: Path, rel: str, verbatim: bool) -> None:
        for item in sorted(d.iterdir()):
            if item.name == "__pycache__":
                continue
            keep = verbatim or is_template_name(item.name)
            r = f"{rel}{item.name if keep else render_names(item.name, names)}"
            if item.is_dir():
                walk(item, r + "/", keep)
                continue
            data = item.read_bytes()
            if not keep:
                try:
                    text = render(data.decode("utf-8"), path, desc or "（待补充）", now, names)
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
