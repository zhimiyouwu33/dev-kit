"""Read a bounded S1 requirement index at an immutable project commit."""

import json
import sys
from pathlib import Path

from devkit.core.brownfield import pin
from devkit.core.project import find_root
from devkit.runtime import (
    design_readiness,
    readiness_inputs,
    requirement_assessment,
    requirement_clarification,
    requirement_review,
    requirements_ledger,
)
from devkit.runtime.design_inputs import git, inventory


def register(subparsers):
    parser = subparsers.add_parser("requirements", help="分页查看 S1 台账、逐项原文定位及增量")
    parser.add_argument("--root", type=Path, help="项目根目录")
    parser.add_argument("--at", default="HEAD", help="读取指定 Git 提交，默认 HEAD")
    select = parser.add_mutually_exclusive_group()
    select.add_argument("--id", help="查看一项说明和一页原文定位")
    select.add_argument("--since", help="与此祖先提交对比，列出新增、修改和移除项")
    parser.add_argument(
        "--section",
        choices=("anchors", "evidence", "relations"),
        help="单项分页的内容，默认原文定位；启用研判后可查证据和关系",
    )
    parser.add_argument("--offset", type=int, default=0, help="同一固定版本上一页的 next_offset")
    parser.add_argument("--limit", type=int, default=10, help="每页 1 至 50 条")
    parser.set_defaults(func=run)


def one_item(root, files, s0, s1, ident):
    oid = readiness_inputs.regular(files, s1["ledger"])
    ledger = requirements_ledger.load(root, oid)
    entries = [entry for entry in ledger if isinstance(entry, dict) and entry.get("id") == ident]
    if len(entries) != 1:
        raise ValueError("当前版本没有唯一匹配的条目标识")
    # Validate the exact item's sources and coverage on their own. This view
    # does not run (or alter) the project's stage gate.
    targets = {anchor["source"] for anchor in entries[0]["anchors"]}
    sources = [source for source in s0["sources"] if source["id"] in targets]
    selected = [key for key in readiness_inputs.labels(s1, "requirements", empty=True) if key == ident]
    coverage = [
        {
            **row,
            "requirements": [key for key in readiness_inputs.labels(row, "requirements", empty=True) if key == ident],
        }
        for row in s1["coverage"]
        if row["source"] in targets
    ]
    ctx = {}
    readiness_inputs.sources(root, {"sources": sources}, files, ctx, {})
    local = {**s1, "coverage": coverage, "requirements": selected}
    readiness_inputs.coverage(local, ctx)
    items = requirements_ledger.validate(root, entries, local, ctx)
    if "assessment" in s1:
        by_id = {entry["id"]: entry for entry in ledger}
        if len(by_id) != len(ledger):
            raise ValueError("研判引用的需求 ID 须唯一")
        row, links, dependencies, disposition = requirement_assessment.item_detail(root, s1, files, by_id, ident)
        extra = dependencies - targets
        if extra:
            supporting = [s for s in s0["sources"] if s["id"] in extra]
            if {s["id"] for s in supporting} != extra:
                raise ValueError("研判引用了未登记的 S0 来源")
            readiness_inputs.sources(root, {"sources": supporting}, files, {}, {})
        items[ident] = {**items[ident], "assessment": row, "relations": links}
        if disposition:
            items[ident]["clarification"] = disposition
    return items, sources


def snapshot(root, revision, *, ident=None, optional=False):
    files = inventory(root, revision)
    s1 = design_readiness.BASE + "/s1.toml"
    data = design_readiness.read(root, revision, s1, files) if s1 in files else {}
    requirement_review.adoption(root, revision, data)
    if "ledger" not in data:
        if optional:
            return {}, {}
        raise ValueError("该固定提交尚未启用 S1 台账，参见 docs/manual/requirements-handoff.md")
    s0 = design_readiness.read(root, revision, design_readiness.START, files)
    if ident is None:
        ctx = {}
        readiness_inputs.validate(root, 0, s0, files, ctx, None)
        readiness_inputs.validate(root, 1, data, files, ctx, None)
        items, used = ctx["ledger_items"], s0["sources"]
        if "clarification_policy" in data:
            requirement_review.retained_ids(root, revision, ctx["clarifications"])
        # Relations are shared by their endpoints. Reordering the same links
        # does not change either requirement's handoff.
        related = {}
        for link in ctx.get("requirement_relations", []):
            edge = (link["source"], link["target"], link["kind"])
            for key in edge[:2]:
                related.setdefault(key, []).append(edge)
        for key, clarification in ctx.get("clarifications", {}).items():
            study = ctx["assessment"][key]
            items[key]["clarification"] = clarification
            items[key]["clarification_inputs"] = (
                study,
                {p: files[p][1] for p in study["evidence"]},
                {s: ctx["source_objects"][s] for s in study["sources"]},
                sorted(related.get(key, ())),
            )
    else:
        items, used = one_item(root, files, s0, data, ident)
        if disposition := items[ident].get("clarification"):
            requirement_review.retained_ids(root, revision, {ident: disposition}, scoped=True)
    sources = {
        s["id"]: {
            "source_kind": "intake" if "intake" in s else "git",
            "locator": s.get("intake") or s["path"],
            "authority": s.get("authority"),
        }
        for s in used
    }
    return items, sources


def index_entry(item):
    row = {key: item[key] for key in ("id", "origin", "status", "summary")}
    disposition = item.get("clarification")
    row["clarification_status"] = disposition["status"] if disposition else "legacy-unverified"
    return row


def page(values, offset, limit):
    if not 0 <= offset <= len(values) or not 1 <= limit <= 50:
        raise ValueError("offset 须在当前清单内，limit 须为 1 至 50")
    end, size = offset, 0
    for row in values[offset : offset + limit]:
        count = len(json.dumps(row, ensure_ascii=False).encode())
        if count > 16384:
            raise ValueError("单条定位超过 16 KiB 的输出预算，请缩短定位元数据")
        if size + count > 16384:
            break
        size += count
        end += 1
    return {
        "total": len(values),
        "offset": offset,
        "next_offset": end if end < len(values) else None,
        "rows": values[offset:end],
    }


def report(root, args):
    if args.section and args.id is None:
        raise ValueError("--section 配合 --id 使用")
    revision = pin(root, args.at)
    items, sources = snapshot(root, revision, ident=args.id)
    result = {
        "revision": revision,
        "validation_scope": "item" if args.id is not None else "ledger",
        "basis": "所列提交的候选台账。阶段审核、指纹及负责人决定须在同一版本另核；当前工作树的 readiness 只判定 HEAD。",
    }
    if args.id is not None:
        item = items[args.id]
        anchors = [{**a, **sources[a["source"]]} for a in item["anchors"]]
        section = args.section or "anchors"
        detail = {}
        if disposition := item.get("clarification"):
            detail["clarification"] = {**disposition, "next": requirement_clarification.NEXT[disposition["status"]]}
        values = anchors
        if "assessment" in item:
            study = item["assessment"]
            detail["assessment"] = {k: study[k] for k in (*requirement_assessment.TEXT, "reuse")}
            detail["assessment"].update(evidence_count=len(study["evidence"]), relation_count=len(item["relations"]))
            if section == "relations":
                values = item["relations"]
            elif section == "evidence":
                files = inventory(root, revision)
                values = [{"path": p, "object": files[p][1]} for p in study["evidence"]]
        elif section != "anchors":
            raise ValueError("此固定提交尚未启用需求研判")
        return {
            **result,
            **detail,
            "scope_note": "只核本项引用的来源与覆盖；其他项、未引用的私有原件及整轮放行均未核。",
            "item": {**index_entry(item), "reason": item["reason"]},
            section: page(values, args.offset, args.limit),
        }
    if args.since is None:
        values = [index_entry(items[key]) for key in sorted(items)]
    else:
        baseline = pin(root, args.since)
        git(root, "merge-base", "--is-ancestor", baseline, revision)
        previous, past_sources = snapshot(root, baseline, optional=True)
        result["since"] = baseline
        values = []
        for key in sorted(items.keys() | previous.keys()):
            before, after = previous.get(key), items.get(key)
            if before is None:
                change = "added"
            elif after is None:
                change = "removed"
            elif before != after or any(past_sources[a["source"]] != sources[a["source"]] for a in after["anchors"]):
                change = "changed"
            else:
                continue
            values.append(
                {
                    **index_entry(after or before),
                    "change": change,
                    "next": "按上一固定版本回查移除项。"
                    if after is None
                    else f"用 --at {revision} --id {key} 回查本项。",
                    "previous_clarification": index_entry(before)["clarification_status"] if before else None,
                    "previous_status": before["status"] if before else None,
                    "current_status": after["status"] if after else None,
                }
            )
    return {**result, **page(values, args.offset, args.limit)}


def run(args):
    try:
        result = report((args.root or find_root()).resolve(), args)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"台账读取受阻：{exc}", file=sys.stderr)
        return 1
