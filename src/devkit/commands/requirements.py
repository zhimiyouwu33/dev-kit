"""Read a bounded S1 requirement index at an immutable project commit."""

import json
import sys
from pathlib import Path

from devkit.core.brownfield import pin
from devkit.core.project import find_root
from devkit.runtime import design_readiness, readiness_inputs, requirements_ledger
from devkit.runtime.design_inputs import git, inventory


def register(subparsers):
    parser = subparsers.add_parser("requirements", help="分页查看 S1 台账、逐项原文定位及增量")
    parser.add_argument("--root", type=Path, help="项目根目录")
    parser.add_argument("--at", default="HEAD", help="读取指定 Git 提交，默认 HEAD")
    select = parser.add_mutually_exclusive_group()
    select.add_argument("--id", help="查看一项说明和一页原文定位")
    select.add_argument("--since", help="与此祖先提交对比，列出新增、修改和移除项")
    parser.add_argument("--offset", type=int, default=0, help="同一固定版本上一页的 next_offset")
    parser.add_argument("--limit", type=int, default=10, help="每页 1 至 50 条")
    parser.set_defaults(func=run)


def one_item(root, files, s0, s1, ident):
    oid = readiness_inputs.regular(files, s1["ledger"])
    entries = [
        entry for entry in requirements_ledger.load(root, oid) if isinstance(entry, dict) and entry.get("id") == ident
    ]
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
    return items, sources


def snapshot(root, revision, *, ident=None, optional=False):
    files = inventory(root, revision)
    s1 = design_readiness.BASE + "/s1.toml"
    data = design_readiness.read(root, revision, s1, files) if s1 in files else {}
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
    else:
        items, used = one_item(root, files, s0, data, ident)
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
    return {key: item[key] for key in ("id", "origin", "status", "summary")}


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
        return {
            **result,
            "scope_note": "只核本项引用的来源与覆盖；其他项、未引用的私有原件及整轮放行均未核。",
            "item": {**index_entry(item), "reason": item["reason"]},
            "anchors": page(anchors, args.offset, args.limit),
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
