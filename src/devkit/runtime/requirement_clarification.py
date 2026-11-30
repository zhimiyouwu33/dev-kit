"""Validate per-requirement clarification against the already verified S1 ledger."""

try:
    from .readiness_structure import labels, rows
    from .requirements_ledger import short_text
except ImportError:
    from readiness_structure import labels, rows
    from requirements_ledger import short_text

LATER_STAGES = {f"S{i}" for i in range(2, 10)}

NEXT = {
    "awaiting-user": "请用户回答所列问题，把真实决定补入 S0 后更新台账与研判。",
    "not-needed": "交 Q2 复核现有依据是否充分。",
    "resolved": "交 Q2 比对负责人决定原文与本项处置。",
    "deferred": "交 Q2 核准后置范围，责任人在指定阶段跟进。",
}


def check_decision(row, item):
    ref = row.get("decision")
    if not isinstance(ref, dict) or set(ref) != {"source", "member", "object", "range"}:
        raise ValueError("decision 须定位本项 owner-decision 原文的 source、member、object、range")
    span = ref["range"]
    if not isinstance(span, list) or len(span) != 2 or any(type(n) is not int for n in span):
        raise ValueError("decision.range 须为两个整数字节偏移")
    if {**ref, "role": "decision"} not in item["anchors"]:
        raise ValueError(f"{item['id']} 的 decision 未匹配台账中已核实的 decision 锚点")
    # Stage authorizations cannot double as the specific underlying owner decision.
    member = ref["member"]
    if member.startswith("docs/architecture/readiness/") and member.endswith(("-decision.toml", "-review.toml")):
        raise ValueError("阶段批准或独审记录不能充当需求裁决原文")


def clarifications(data, stage, entries, *, ident=None):
    if "clarification_policy" not in stage:
        if "clarifications" in data:
            raise ValueError("提供 clarifications 须在 S1 明确采用 clarification_policy=v1")
        return {}
    if "clarifications" not in data:
        raise ValueError("v1 缺少 clarifications，请按稳定需求 ID 恢复澄清处置")
    index = {}
    for row in rows(data, "clarifications", optional=True):
        ids = labels(row, "requirements")
        if ident is not None and ident not in ids:
            continue
        if set(ids) - entries.keys() or set(ids) & index.keys():
            raise ValueError("澄清引用未知或重复的需求 ID")
        status = row.get("status")
        if status not in NEXT:
            raise ValueError("澄清 status 须为 not-needed / awaiting-user / resolved / deferred")
        expected = {"requirements", "status", "reason"}
        short_text(row, "reason", 500)
        if status in {"resolved", "deferred"}:
            expected.add("decision")
        if status == "awaiting-user" and "scope" in row:
            expected.add("scope")
            if row["scope"] not in {"local", "global"}:
                raise ValueError("待决事项的 scope 须为 local 或 global")
        if status == "deferred":
            expected.update(("scope", "stage", "owner", "impact"))
            if row.get("scope") != "local" or row.get("stage") not in LATER_STAGES:
                raise ValueError("仅可后置局部事项：scope=local 且 stage 为 S2 至 S9")
            short_text(row, "owner", 100)
            short_text(row, "impact", 500)
        if set(row) != expected:
            raise ValueError(f"{status} 澄清记录应包含 {', '.join(sorted(expected))}")
        for key in ids:
            entry = entries[key]
            if status in {"resolved", "deferred"}:
                check_decision(row, entry)
            # An approved local detail can wait while the main requirement proceeds.
            # A pending technical assessment alone does not require another interview.
            ledger_status = entry["status"]
            if (
                (ledger_status == "conflict" and status != "awaiting-user")
                or (status == "deferred" and ledger_status not in {"selected", "deferred"})
                or (
                    ledger_status == "deferred"
                    and status == "not-needed"
                    and not any(anchor["role"] == "decision" for anchor in entry["anchors"])
                )
            ):
                raise ValueError(f"{key} 的澄清处置与台账状态不一致")
            index[key] = {k: v for k, v in row.items() if k != "requirements"}
    expected_ids = entries.keys() if ident is None else {ident}
    if not expected_ids <= index.keys():
        raise ValueError("每个需求 ID 必须有一份澄清记录")
    return index
