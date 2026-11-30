"""Project public source, capability and responsibility fields from early design records."""

from devkit.runtime import design_chain


def fields(record, *names):
    result = {}
    for k in names:
        value = record.get(k)
        if k in {
            "areas",
            "shared",
            "requirements",
            "depends_on",
            "components",
            "participants",
            "interfaces",
            "capabilities",
            "target_paths",
        }:
            if isinstance(value, list) and all(isinstance(v, str) for v in value):
                result[k] = value
        elif isinstance(value, str) or (k == "blocking" and isinstance(value, bool)):
            result[k] = value
        elif (
            k == "ranges"
            and isinstance(value, list)
            and all(isinstance(span, list) and len(span) == 2 and all(type(v) is int for v in span) for span in value)
        ):
            result[k] = value
    return result


def rows(data, name):
    if not isinstance(data.get(name), list) or not all(isinstance(row, dict) for row in data[name]):
        return []
    return data[name]


def add(stage, group, row):
    stage["groups"].setdefault(group, []).append(row)


def evidence(stage, files, path):
    if isinstance(path, str) and files.get(path, ("",))[0] in {"100644", "100755"}:
        stage["evidence"][path] = files[path][1]


def source_rows(stage, data):
    ids, protected = {}, set()
    for i, item in enumerate(rows(data, "sources"), 1):
        label = f"source-{i}"
        if isinstance(item.get("id"), str):
            ids[item["id"]] = label
        if isinstance(item.get("path"), str):
            protected.add(item["path"])
        add(stage, "来源索引", {"source": label, "kind": "私有收件" if "intake" in item else "Git 原件"})
    missing = data.get("missing")
    if isinstance(missing, list):
        stage["gaps"] += [p for p in missing if isinstance(p, str)]
        add(stage, "缺件盘点", {"count": len(missing)})
    elif data:
        stage["gaps"].append("本次盘点未声明缺件清单。")
    return ids, protected


def design_records(stages, data):
    ids, protected = source_rows(stages[0], data[0])
    for req in data[1].get("requirements", []) if isinstance(data[1].get("requirements"), list) else []:
        if isinstance(req, str):
            add(stages[1], "需求", {"id": req})
    for row in rows(data[1], "capabilities"):
        add(stages[1], "能力树", fields(row, "id", "title", "parent", "requirements", "tier", "kind", "priority"))
    if data[1] and not rows(data[1], "capabilities"):
        stages[1]["gaps"].append("已有需求列表，能力层级尚未登记。")
    for index, row in enumerate(rows(data[1], "coverage"), 1):
        # Finding, member name, raw intake ID and source text stay with the source owner.
        add(
            stages[1],
            "来源覆盖",
            {
                "entry": index,
                "source": ids.get(str(row.get("source")), "unknown"),
                **fields(row, "ranges", "requirements", "effect"),
            },
        )
    if data[2]:
        add(stages[2], "全局设计", fields(data[2], "goal", "boundaries", "journey", "failure", "components"))
        if "assessment" in data[1]:
            capabilities(stages, data)
        for row in rows(data[2], "relationships"):
            add(stages[2], "组件关系", fields(row, "id", "source", "target", "contract", "writer", "requirements"))
        for row in rows(data[2], "questions"):
            add(stages[2], "未决问题", fields(row, "question", "owner", "scope", "blocking"))
    for row in rows(data[3], "areas"):
        add(
            stages[3],
            "工程责任区",
            fields(
                row,
                "id",
                "parent",
                "ownership",
                "requirements",
                "contract",
                "maturity",
                "reason",
                "alternative",
                "reconsider_if",
                "depends_on",
                "decision_ref",
                "interfaces",
            ),
        )
        missing = [k for k in ("reason", "alternative", "depends_on") if k not in row]
        if missing:
            stages[3]["gaps"].append(f"{row.get('id')} 尚未登记 {', '.join(missing)}。")
    for row in rows(data[3], "domains"):
        add(
            stages[3],
            "逻辑领域树",
            fields(
                row,
                "id",
                "title",
                "parent",
                "requirements",
                "areas",
                "shared",
                "depends_on",
                "reason",
                "alternative",
                "reconsider_if",
                "decision_ref",
                "capabilities",
            ),
        )
    if data[3] and "domains" not in data[3]:
        stages[3]["gaps"].append("已登记工程责任范围；业务逻辑领域及其层级、映射须查原设计正文。")
    for row in rows(data[3], "shared"):
        add(stages[3], "公共责任", fields(row, "id", "owner", "contract", "participants", "requirements", "interfaces"))
    return protected


def capabilities(stages, data):
    stage = stages[2]
    try:
        selected = design_chain.labels(data[1], "requirements", empty=True)
    except ValueError:
        stage["gaps"].append("S1 需求清单无法核实，不能定稿能力树")
        return
    ctx = {
        "draft_capabilities": rows(data[1], "capabilities"),
        "capability_base": stages[1]["evidence"].get("docs/architecture/readiness/s1.toml"),
        "requirements": set(selected),
    }
    try:
        design_chain.global_design(data[2], ctx)
    except (TypeError, ValueError, KeyError) as exc:
        stage["gaps"].append(f"功能体系无法核对：{exc}")
        return
    for node in ctx["features"].values():
        add(
            stage,
            "有效功能树",
            fields(
                node,
                "id",
                "title",
                "parent",
                "requirements",
                "tier",
                "kind",
                "priority",
                "necessity",
                "maturity",
                "basis",
                "depends_on",
            ),
        )
    for row in rows(data[2], "constraints"):
        add(stage, "横向约束", fields(row, "id", "requirements", "acceptance"))
    for order, row in enumerate(rows(data[2], "failure_sequence"), 1):
        add(stage, "目标失败时序", {"step": order, **fields(row, "interface", "event", "recovery")})
