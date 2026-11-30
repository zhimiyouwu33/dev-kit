"""Bind early design materials to the stage and regional gate that actually verified them."""

import re

from devkit.core.blueprint_records import add, design_records, evidence, fields, rows
from devkit.runtime import design_readiness as readiness


def gate(stage, result, files, protected):
    if result.get("record"):
        stem = result["record"].removesuffix(".toml")
        for suffix in (".toml", "-review.toml", "-decision.toml"):
            evidence(stage, files, stem + suffix)
    for p in result.get("evidence", []):
        if p not in protected:
            evidence(stage, files, p)
    state = result.get("status", "approved")
    add(
        stage,
        "审核与决定",
        {
            **fields(
                result,
                "area",
                "record",
                "review",
                "reviewer",
                "decision",
                "owner",
                "submitted",
                "review_revision",
                "fingerprint",
            ),
            "status": state,
        },
    )
    return state


def early(root, revision, files, stages):
    base = readiness.BASE
    records = {}
    for p in sorted(files):
        if re.fullmatch(re.escape(base) + r"/(?:s[0-3]|areas/.+/s4)\.toml", p):
            i = int(p[-6])
            evidence(stages[i], files, p)
            try:
                records[p] = readiness.read(root, revision, p, files)
            except (ValueError, TypeError):
                records[p] = {}
                stages[i]["gaps"].append(f"无法读取阶段记录 {p}")
    data = [records.get(f"{base}/s{i}.toml", {}) for i in range(4)]
    protected = design_records(stages, data)
    if "assessment" in data[1]:
        inputs = data[1].get("inputs", [])
        if isinstance(inputs, list):
            private_paths = {p for p in inputs if isinstance(p, str)}
            protected.update(private_paths)
            objects = {p: files[p][1] for p in private_paths if p in files}
            add(stages[1], "研判依据", {"fingerprint": readiness.fingerprint(objects)})
    elif data[1]:
        stages[1]["gaps"].append("旧格式没有本版 Q1/Q2 研判认证；Q3 功能体系未按完整流程验证。")
    approved = []
    current = readiness.walk(root, revision, None, approved=approved)
    local_states = {}
    if current["status"] == "choose-area":
        for area in current["areas"]:
            result = readiness.walk(root, revision, area)
            local_states[area] = {**result, "status": "approved"} if result["status"] == "ready" else result
    for path, record in records.items():
        stage = stages[int(path[-6])]
        status = "upstream-unverified"
        if stage is stages[4]:
            area = path.removeprefix(base + "/areas/").removesuffix("/s4.toml")
            declared = record.get("area")
            if declared != area:
                status = "area-mismatch"
            elif current["status"] in {"choose-area", "no-areas"} and area not in local_states:
                status = "unregistered-area"
            elif area in local_states:
                status = local_states[area]["status"]
            if status in {"unregistered-area", "area-mismatch"}:
                add(
                    stage,
                    "待处置区域记录",
                    {
                        "record": path,
                        "area": area,
                        "declared_area": declared if isinstance(declared, str) else None,
                        "status": status,
                    },
                )
                stage["gaps"].append(f"{area} 的规格未绑定获准区域：核对 S3 区域登记、S4 路径与声明。")
                continue
        inputs = record.get("inputs")
        refs = []
        for p in inputs if isinstance(inputs, list) else []:
            if isinstance(p, str) and p not in protected:
                evidence(stage, files, p)
                if p in stage["evidence"]:
                    refs.append(p)
        if stage is stages[4]:
            group = "区域规格" if status == "approved" else "待核区域规格"
            add(
                stage,
                group,
                {
                    **fields(
                        record,
                        "area",
                        "scope",
                        "contract",
                        "acceptance",
                        "failure",
                        "interfaces",
                        "requirements",
                        "target_paths",
                    ),
                    "record": path,
                    "status": status,
                    "inputs": refs,
                },
            )
            for row in rows(record, "resolutions"):
                group = "局部裁决" if status == "approved" else "待核局部裁决"
                add(
                    stage,
                    group,
                    {"area": area, "record": path, "status": status, **fields(row, "question", "decision")},
                )
    for result in approved:
        stage = stages[int(result["stage"][1:])]
        stage["status"] = gate(stage, result, files, protected)
    # A portable clone can retain historical review records after losing private inputs.
    # Show the recorded result separately from what the current gate can establish.
    for path in records:
        i = int(path[-6])
        if i <= int(current["stage"][1:]):
            continue
        stage = stages[i]
        stage["status"] = "upstream-unverified"
        for suffix, names in (
            ("-review", ("result", "revision", "reviewer")),
            ("-decision", ("decision", "review_revision", "owner")),
        ):
            receipt = path.removesuffix(".toml") + suffix + ".toml"
            if receipt in files:
                evidence(stage, files, receipt)
                try:
                    historical = readiness.read(root, revision, receipt, files)
                except ValueError:
                    continue
                add(stage, "当地记录（本次未复验）", {"record": receipt, **fields(historical, *names)})
                for ref in historical.get("evidence", []) if isinstance(historical.get("evidence"), list) else []:
                    if isinstance(ref, str) and ref not in protected:
                        evidence(stage, files, ref)
    if current["status"] == "choose-area":
        statuses = [gate(stages[4], local, files, protected) for local in local_states.values()]
        all_same = len(set(statuses)) == 1 and "待处置区域记录" not in stages[4]["groups"]
        stages[4]["status"] = statuses[0] if all_same else "by-area"
        return any(s == "approved" for s in statuses), protected
    if current["status"] == "no-areas":
        stages[4]["status"] = "by-area" if "待处置区域记录" in stages[4]["groups"] else "no-areas"
    else:
        stage = stages[int(current["stage"][1:])]
        stage["status"] = gate(stage, current, files, protected)
        if current["status"] == "blocked":
            if current["stage"] == "S0" and any("intake" in r for r in rows(data[0], "sources")):
                stage["gaps"].append("本机无法核实私有原件、收件权限或对应审核链。")
            stage["gaps"].append("送审条件、原件或原有指纹无法核实。在项目内运行 devkit design readiness 定位。")
    return current["status"] == "not-enabled", protected
