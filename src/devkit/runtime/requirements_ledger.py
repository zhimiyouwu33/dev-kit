"""Validate the optional S1 ledger against fixed, actually covered S0 members."""

import json
import re
import tomllib

try:
    from . import requirement_text
    from .design_inputs import git, strings
except ImportError:
    import requirement_text
    from design_inputs import git, strings

ORIGINS = {"user", "observation", "inference"}
STATUSES = {"selected", "pending", "conflict", "deferred", "rejected", "superseded"}


def short_text(row, key, limit):
    value = row.get(key)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{key} 需要 1 至 {limit} 字的内容")
    return value


def covered(ranges, start, end):
    if start >= end:
        return False
    for left, right in ranges:
        if left > start:
            break
        start = max(start, right)
        if start >= end:
            return True
    return False


def validate_anchors(item, covers, ctx, spans):
    objects = ctx["source_objects"]
    refs = item.get("anchors")
    if not isinstance(refs, list) or not refs:
        raise ValueError(f"{item['id']} 缺少原文定位")
    positions = set()
    roles = set()
    for anchor in refs:
        if not isinstance(anchor, dict) or set(anchor) != {"source", "member", "object", "range", "role"}:
            raise ValueError("定位须写明 source、member、object、range、role")
        source, member, span = anchor["source"], anchor["member"], anchor["range"]
        if not isinstance(source, str) or not isinstance(member, str):
            raise ValueError("来源及成员须为原清单中的名称")
        if source not in objects or member not in objects[source] or anchor["object"] != objects[source][member]:
            raise ValueError(f"{item['id']} 的来源、成员或固定对象不匹配")
        if len(source.encode()) > 128 or len(json.dumps(member, ensure_ascii=False).encode()) > 4098:
            raise ValueError("台账定位的来源号最多 128 字节、成员名 JSON 转义后最多 4096 字节")
        key = (source, member)
        if not isinstance(span, list) or len(span) != 2 or not all(type(n) is int for n in span):
            raise ValueError("定位区间须为两个整数字节偏移")
        start, end = span
        if not covered(covers[key]["ranges"], start, end):
            raise ValueError(f"{item['id']} 的原文位置超出已读范围")
        role = anchor["role"]
        if role not in ("basis", "decision") or (*key, start, end) in positions:
            raise ValueError("每个原文定位须唯一，并标记 basis 或 decision")
        authority = ctx["source_authorities"][source]
        if authority not in (None, "unknown", "implementation", "user-expression", "owner-decision"):
            raise ValueError(
                "台账所引来源的 authority 须为 user-expression / owner-decision / implementation / unknown"
            )
        if role == "basis" and item["origin"] == "user" and authority not in ("user-expression", "owner-decision"):
            raise ValueError("用户表达须锚定 S0 的 user-expression 或 owner-decision 来源")
        if role == "decision" and authority != "owner-decision":
            raise ValueError("决定定位须来自 S0 标记 authority=owner-decision 的来源")
        positions.add((*key, start, end))
        roles.add(role)
        spans.setdefault(key, set()).add((start, end))
        if item["status"] == "selected" and item["id"] not in covers[key]["requirements"]:
            raise ValueError(f"{item['id']} 的覆盖记录未关联该需求")
    if "basis" not in roles:
        raise ValueError("缺少需求原话、实现观察或意图推断的依据位置")
    if item["status"] == "selected" and item["origin"] != "user" and "decision" not in roles:
        raise ValueError("实现观察或推测的意图须有另行确认的决定原文才可入选")


def load(root, oid):
    data = tomllib.loads(git(root, "cat-file", "blob", oid).decode())
    if set(data) != {"items"} or not isinstance(data["items"], list):
        raise ValueError("台账须以 items 列出全部条目")
    return data["items"]


def read(root, oid, stage, ctx):
    return validate(root, load(root, oid), stage, ctx)


def validate(root, entries, stage, ctx):
    covers = {(c["source"], c["member"]): c for c in stage["coverage"]}
    items = {}
    mapped = {key: set() for key in covers}
    spans = {}
    for item in entries:
        if not isinstance(item, dict) or set(item) != {"id", "origin", "status", "summary", "reason", "anchors"}:
            raise ValueError("每项须包含 id、origin、status、summary、reason、anchors")
        ident = short_text(item, "id", 64)
        if not re.fullmatch(r"[\w.-]+", ident) or ident in items:
            raise ValueError("条目标识须唯一，只能含文字、数字、点、下划线或短横线")
        if item["origin"] not in ORIGINS or item["status"] not in STATUSES:
            raise ValueError(f"{ident} 的来源性质或处置未知")
        short_text(item, "summary", 300)
        short_text(item, "reason", 500)
        validate_anchors(item, covers, ctx, spans)
        if item["status"] == "selected":
            for anchor in item["anchors"]:
                mapped[anchor["source"], anchor["member"]].add(ident)
        items[ident] = item
    selected = {key for key, item in items.items() if item["status"] == "selected"}
    if selected != set(strings(stage.get("requirements"), "requirements", empty=True)):
        raise ValueError("S1 requirements 须与台账 selected 条目完全一致")
    if any(mapped[key] != set(row["requirements"]) for key, row in covers.items()):
        raise ValueError("每项 S1 成员覆盖须能回到该成员的入选原文定位")
    requirement_text.check(root, ctx, spans)
    return items
