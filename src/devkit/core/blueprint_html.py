"""Build a self-contained offline page and write or verify its immutable bundle."""

import json
import tempfile
from pathlib import Path

from devkit.core.blueprint_tables import STATUS, anchor, cell, diagram_body, document, esc, table, tree

STYLE = """
:root{color-scheme:light;font:16px/1.55 system-ui,sans-serif;color:#193333;background:#f5f6f2}
*{box-sizing:border-box}body{margin:0}header,main{max-width:76rem;margin:auto;padding:1.25rem}
header{padding-top:2.4rem}h1{font:650 clamp(2rem,5vw,3.8rem)/1.15 system-ui,sans-serif;margin:.5rem 0}
h2,h3,p{margin:.7rem 0}h2{font-size:1.55rem}h3{font-size:1.04rem}a{color:#00635d}
nav{display:flex;gap:.65rem;flex-wrap:wrap;margin:1rem 0}nav a,.state{background:#e0ece4;padding:.2rem .55rem}
section,article{border-top:2px solid #406c64;background:white;padding:1rem 1.35rem;margin:1.2rem 0}
section h2 small{font-size:.72em;color:#416860}details{margin:.8rem 0}summary{cursor:pointer;color:#24574d}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.9rem}
td,th{text-align:left;vertical-align:top;padding:.4rem .55rem;border-bottom:1px solid #d7e0da}
th{background:#eff3ef}td,code,pre{overflow-wrap:anywhere}code{font-size:.87em}
pre{white-space:pre-wrap}.tree ul{border-left:2px solid #92b4a8;padding-left:1.15rem}.gap{color:#714318}
@media print{header,main{max-width:none}section{break-inside:auto}nav{display:none}}
"""


def render(view):
    docs = view.get("documents", {})
    stages = view["stages"]
    status = next((s for s in stages[:5] if s["status"] not in {"approved", "no-areas"}), stages[5])
    out = [
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" '
        'content="width=device-width, initial-scale=1"><title>持续架构蓝图</title>',
        "<style>" + STYLE + "</style>",
        "<header><h1>持续架构蓝图</h1>",
        f"<p>方案进度 · {status['id']} {esc(status['title'])} · "
        f"{esc(STATUS.get(status['status'], status['status']))}</p><p>固定提交 <code>{esc(view['revision'])}</code> · "
        '<a href="blueprint.json">结构化数据</a></p><nav>',
        *[f'<a href="#{s["id"]}">{s["id"]} {esc(s["title"])}</a>' for s in stages],
        "</nav></header><main>",
    ]
    goals = stages[2]["groups"].get("全局设计", [])
    if goals and goals[0].get("goal"):
        out.append("<p><strong>项目目标</strong>　" + esc(goals[0]["goal"]) + "</p>")
    capabilities = (
        stages[2]["groups"].get("有效功能树")
        or stages[1]["groups"].get("能力树")
        or stages[1]["groups"].get("需求", [])
    )
    domains = stages[3]["groups"].get("逻辑领域树", [])
    areas = stages[3]["groups"].get("工程责任区", [])
    if capabilities or domains or areas:
        out.append("<article><h2>能力与责任归属</h2>")
        if capabilities:
            names = "、".join(esc(r.get("title", r.get("id", ""))) for r in capabilities)
            stage_link = "#S2" if "有效功能树" in stages[2]["groups"] else "#S1"
            out.append(f'<p><a href="{stage_link}">能力与需求</a>　{names}</p>')
        if domains:
            out.append("<h3>业务逻辑领域</h3>" + tree(domains))
        if areas:
            out.append("<h3>工程责任区</h3>")
        for item in areas:
            out.append(f'<p><a href="#S3">{esc(item.get("id", ""))}</a>　{esc(item.get("ownership", ""))}</p>')
        out.append(
            '<p><a href="#S3">领域取舍、公共契约与改判条件</a>　<a href="#S5">目标目录与实际工作区</a></p></article>'
        )
    actions = {
        "blocked": "回到资料所属项目，核对当前受阻阶段的来源、独审与输入指纹。",
        "needs-review": "请独立审核人从固定提交核对依据。",
        "needs-decision": "请项目负责人核对独审结果并作决定。",
        "needs-material": "补齐实际阶段输入，并在原项目记录出处。",
        "by-area": "选定一个区域，核对其规格、未决问题与本区决定。",
    }
    if status["status"] in actions:
        out.append(f'<p><strong>下一步</strong>　<a href="#{status["id"]}">{esc(actions[status["status"]])}</a></p>')
    if delta := view.get("delta"):
        changed = "、".join(row["stage"] for row in delta["changed"]) or "无"
        out.append(
            f"<article><h2>从上一提交到本次的变化</h2><code>{esc(delta['from'])}</code><p>涉及 {changed}。"
            f" 可沿用的阶段视图：{'、'.join(delta['unchanged']) or '无'}。</p>"
        )
        for row in delta["changed"]:
            out.append(
                f"<p>{row['stage']}：{esc(STATUS.get(row['before'], row['before']))} → "
                f"{esc(STATUS.get(row['after'], row['after']))}。{esc('、'.join(row['changed_evidence']))}</p>"
            )
        for key, title in (("direct", "直接涉及"), ("dependent", "依赖传播")):
            for area, reasons in delta["areas"][key].items():
                out.append(f"<p>{title} · {esc(area)}：{esc('、'.join(reasons))}</p>")
        if unknown := delta["areas"]["unknown"]:
            out.append(f"<p>仍需人工定位：{esc('、'.join(unknown))}</p>")
        out.append("</article>")
    for s in stages:
        out.append(
            f'<section id="{s["id"]}"><h2><small>{s["id"]}</small> {esc(s["title"])}</h2>'
            f"<span class=state>{esc(STATUS.get(s['status'], s['status']))}</span>"
        )
        if s.get("upstream"):
            out.append("<p>本轮上游尚未放行。以下仅展示可核实的物料。</p>")
        for group, entries in s["groups"].items():
            out.append(f"<h3>{esc(group)}</h3>")
            if group in ("能力树", "有效功能树", "逻辑领域树"):
                out.append(tree(entries))
            if group in ("目标目录", "设计公共写域"):
                paths = set()
                for item in entries:
                    parts = item["path"].split("/")
                    paths.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
                out.append(
                    tree(
                        [
                            {"id": p, "title": p.split("/")[-1], "parent": p.rpartition("/")[0] or None}
                            for p in sorted(paths)
                        ]
                    )
                )
            if group in ("组件关系", "施工节点公开依赖"):
                for item in entries:
                    left, right = ("source", "target") if "source" in item else ("caller", "provider")
                    out.append(f"<p>{esc(item.get(left, ''))} → {esc(item.get(right, ''))}</p>")
            out.append(table(group, entries, docs))
        if s["gaps"]:
            out.append("<ul class=gap>" + "".join(f"<li>{esc(g)}</li>" for g in s["gaps"]) + "</ul>")
        if s["evidence"]:
            out.append("<details><summary>固定证据与 Git 对象</summary><ul>")
            for path, blob in s["evidence"].items():
                out.append(f"<li>{cell('path', path, docs)} · <code>{esc(blob)}</code></li>")
            out.append("</ul></details>")
        out.append("</section>")
    for p, source in docs.items():
        body = diagram_body(source, view.get("diagrams", {}).get(p, {})) if p.endswith(".mmd") else document(source)
        out.append(f'<article id="{anchor("doc", p)}"><h2>{esc(p)}</h2>{body}</article>')
    return "".join([*out, "</main></html>\n"])


def serialize(view):
    return json.dumps(view, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def export(view, destination, check=False):
    """A bundle is immutable. A second run verifies/reuses it; refresh into a new directory."""
    payloads = {"blueprint.json": serialize(view), "index.html": render(view)}
    if ".git" in destination.parts:
        raise ValueError("输出目录不可位于 Git 元数据内")
    if destination.is_symlink() or any(p.is_symlink() for p in destination.parents):
        raise ValueError("输出目录须为实际目录")
    if destination.exists():
        if not destination.is_dir():
            raise ValueError("输出位置不是目录")
        existing = {p.name for p in destination.iterdir()}
        if existing or check:
            if existing == set(payloads) and all(
                (destination / p).is_file()
                and not (destination / p).is_symlink()
                and (destination / p).read_bytes() == data.encode()
                for p, data in payloads.items()
            ):
                return
            raise ValueError("离线页缺失、输入或产物已变化；请指定新的空目录重新导出")
    if check:
        raise ValueError("没有可核对的离线蓝图")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        bundle = Path(tmp) / "bundle"
        bundle.mkdir()
        for name, data in payloads.items():
            (bundle / name).write_text(data, encoding="utf-8")
        bundle.rename(destination)
