"""Escaped tables, hierarchies and source excerpts for the offline blueprint reader."""

import hashlib
import html
import json
import re

STATUS = {
    "unregistered-area": "S3 未登记本区，待处置",
    "area-mismatch": "记录路径与声明区域不一致，待处置",
    "upstream-unverified": "已有历史材料，上游依据待复验",
    "not-reached": "尚无到达凭据",
    "not-enabled": "未启用方案准备",
    "needs-material": "待补材料",
    "approved": "已独审并获准进入下一步",
    "needs-review": "待独审",
    "needs-decision": "待负责人决定",
    "blocked": "依据不可核实或已失效",
    "by-area": "按区域分别判断",
    "no-areas": "本轮无施工区域",
    "revise": "独审要求返修",
    "insufficient": "独审证据不足",
    "defer": "已暂缓",
    "discuss": "继续讨论",
    "second-opinion": "等待第二意见",
    "design-recorded": "已有布局记录",
    "baseline-verified": "本机已核验基线",
    "implementation-observed": "发现派发分支的后续提交",
    "handoff-recorded": "已记录区域交接",
    "candidate-observed": "发现固定联合候选",
    "candidate-unverified": "候选尚未通过验证",
    "candidate-tests-passed": "本机候选测试回执通过",
    "local-release-snapshot": "已核对本地发布快照",
}
LABELS = dict(
    id="标识",
    title="名称",
    requirements="需求",
    source="来源",
    step="顺序",
    message="消息",
    line_style="连线",
    relation="关系标签",
    sender="发送方",
    receiver="接收方",
    origin_node="起点",
    end_node="终点",
    target="目标",
    parent="上级",
    areas="对应工程责任区",
    shared="对应公共责任",
    kind="类型",
    tier="功能分级",
    priority="优先级",
    necessity="必要性",
    basis="分级依据",
    writer="权威写者",
    event="异常事件",
    recovery="恢复结果",
    interfaces="接口",
    target_paths="目标目录",
    capabilities="能力归属",
    authority="派发凭据",
    inputs="引用依据",
    passed_count="实际通过数",
    ranges="已读字节",
    entry="覆盖项",
    count="数量",
    effect="影响",
    goal="目标",
    boundaries="边界",
    journey="旅程",
    failure="失败语义",
    ownership="主责",
    contract="契约",
    depends_on="依赖",
    reason="拆分依据",
    reconsider_if="改判条件",
    alternative="备选",
    maturity="详细度",
    decision_ref="决定出处",
    area="区域",
    declared_area="记录声明的区域",
    scope="范围",
    owner="负责人",
    review="独审结论",
    decision="决定",
    record="阶段记录",
    reviewer="审核人",
    status="状态",
    submitted="送审提交",
    review_revision="独审提交",
    fingerprint="输入指纹",
    participants="参与方",
    acceptance="验收标准",
    branch="分支",
    roots="写入目录",
    path="路径",
    base="基点",
    revision="提交",
    tip="区域提交",
    components="组件",
    question="问题",
    blocking="阻断",
    present="实际存在",
    matches="符合目标",
    all_deps="依赖所有节点",
    ticket="工单",
    dispatch="派发对象",
    caller="调用方",
    provider="提供方",
    interface="公开入口",
    changed_count="变更路径数",
    passed="通过",
    selected="参与区域",
    release="版本",
    tag="标签",
    tested="受验提交",
    skipped="跳过",
    modules="模块版本",
    contracts="契约版本",
    failures="失败",
    errors="错误",
)


def esc(value):
    return html.escape(str(value), quote=True)


def anchor(prefix, text):
    return prefix + hashlib.sha256(str(text).encode()).hexdigest()[:20]


def cell(key, value, docs):
    if isinstance(value, list):
        return "、".join(cell(key, v, docs) for v in value) or "（无）"
    if isinstance(value, dict):
        return esc(json.dumps(value, ensure_ascii=False, sort_keys=True))
    if isinstance(value, bool):
        return "是" if value else "否"
    if key == "status":
        return esc(STATUS.get(value, value))
    if isinstance(value, str) and value in docs:
        return f'<a href="#{anchor("doc", value)}">{esc(value)}</a>'
    if key == "requirements":
        return f'<a href="#{anchor("req", value)}">{esc(value)}</a>'
    return esc(value)


def table(group, entries, documents):
    keys = list(dict.fromkeys(k for item in entries for k in item))
    parts = [
        "<div class=scroll><table><thead><tr>",
        *[f"<th>{esc(LABELS.get(k, k))}</th>" for k in keys],
        "</tr></thead><tbody>",
    ]
    for row in entries:
        ident = f' id="{anchor("req", row.get("id"))}"' if group == "需求" else ""
        parts += [f"<tr{ident}>", *[f"<td>{cell(k, row.get(k, ''), documents)}</td>" for k in keys], "</tr>"]
    return "".join([*parts, "</tbody></table></div>"])


def tree(entries):
    """Use explicit logical parents; physical path ancestry is drawn only for the directory view."""
    children = {}
    for node in entries:
        if isinstance(node.get("id"), str):
            parent = node.get("parent")
            if parent is None or isinstance(parent, str):
                children.setdefault(parent, []).append(node)

    def branch(parent, seen):
        parts = []
        for n in children.get(parent, []):
            key = n["id"]
            if key not in seen:
                label = esc(n.get("title") or key)
                nested = branch(key, seen | {key})
                if nested:
                    label = f"<details open><summary>{label}</summary>{nested}</details>"
                parts.append(f"<li>{label}</li>")
        return "<ul>" + "".join(parts) + "</ul>" if parts else ""

    return '<div class="tree">' + branch(None, set()) + "</div>"


def document(text):
    # Render only headings and ordinary pipe tables. Never activate links, images or embedded HTML.
    lines = text.splitlines()
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"[| :\-]+", lines[i + 1]):
            names = [x.strip() for x in line.strip("|").split("|")]
            i += 2
            values = []
            while i < len(lines) and lines[i].startswith("|"):
                values.append(dict(zip(names, (x.strip() for x in lines[i].strip("|").split("|")), strict=False)))
                i += 1
            out.append(table("", values, {}) if values else "")
            continue
        if line.strip():
            out.append(f"<h3>{esc(line.lstrip('# '))}</h3>" if line.startswith("#") else f"<p>{esc(line)}</p>")
        i += 1
    return "".join(out)


def diagram_body(source, diagram):
    original = f"<pre>{esc(source)}</pre>"
    if diagram.get("status") != "tabulated":
        return "<p>图源含当前阅读页不支持的语法，完整原文如下。</p>" + original
    titles = {n["id"]: n["title"] for n in diagram["nodes"]}
    sequence = diagram["kind"] == "sequence"
    rows = []
    for edge in diagram["edges"]:
        endpoints = {
            "sender" if sequence else "origin_node": titles[edge["source"]],
            "receiver" if sequence else "end_node": titles[edge["target"]],
        }
        values = (
            {"step": edge["step"], **endpoints, "message": edge["message"]}
            if sequence
            else {**endpoints, "relation": edge["relation"]}
        )
        rows.append({**values, "line_style": edge["line_style"]})
    heading = "消息时序" if sequence else "有向关系"
    return (
        "<h3>"
        + heading
        + "</h3>"
        + table("", rows, {})
        + "<h3>参与者与图中标识</h3>"
        + table("", diagram["nodes"], {})
        + "<details><summary>固定 Mermaid 图源</summary>"
        + original
        + "</details>"
    )
