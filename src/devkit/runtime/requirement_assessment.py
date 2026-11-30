"""Read S1 judgements and requirement lineage without changing the legacy ledger format."""

import tomllib

try:
    from . import requirement_clarification
    from .design_inputs import git, path_name
    from .readiness_structure import labels, rows
    from .requirements_ledger import short_text
except ImportError:
    import requirement_clarification
    from design_inputs import git, path_name
    from readiness_structure import labels, rows
    from requirements_ledger import short_text

TEXT = (
    "goal",
    "value",
    "constraints",
    "feasibility",
    "cost",
    "risk",
    "verification",
    "recommendation",
    "reconsider_if",
    "reuse_reason",
)
REUSE = {"existing", "direct", "adapt", "combine", "custom", "unknown", "none"}
KINDS = {"duplicates", "conflicts", "supersedes", "withdraws", "split-from", "merged-from"}


def load(root, stage, files):
    path = path_name(stage["assessment"])
    if path not in stage["inputs"] or path == stage.get("ledger"):
        raise ValueError("assessment 须单独列入 S1 inputs 并与台账分开")
    if files.get(path, (None,))[0] not in ("100644", "100755"):
        raise ValueError(f"固定提交缺少研判文件 {path}")
    data = tomllib.loads(git(root, "cat-file", "blob", files[path][1]).decode())
    if "assessments" not in data or set(data) - {"assessments", "relations", "clarifications"}:
        raise ValueError("研判文件须提供 assessments 并可选填 relations、clarifications")
    return data


def assessments(data, stage, entries, files, *, ident=None):
    """A scoped lookup ignores unrelated judgements but checks its own references."""
    index = {}
    allowed = set(stage["inputs"]) - {stage["ledger"], stage["assessment"]}
    for row in rows(data, "assessments", optional=True):
        ids = labels(row, "requirements")
        if ident is not None and ident not in ids:
            continue
        if set(ids) - entries.keys() or index.keys() & set(ids):
            raise ValueError("每个需求只可引用一份研判，且须来自本版台账")
        disposition = {k: short_text(row, k, 400) for k in TEXT}
        if row.get("reuse") not in REUSE:
            raise ValueError("reuse 须列出当前方案的复用方式或 unknown")
        evidence = labels(row, "evidence")
        if set(evidence) - allowed or any(files.get(p, (None,))[0] not in ("100644", "100755") for p in evidence):
            raise ValueError("研判 evidence 须引用单独列入 S1 inputs 的实际文件")
        for p in evidence:
            path_name(p)
        deps = labels(row, "sources", empty=True) if "sources" in row else []
        checked = {**disposition, "reuse": row["reuse"], "evidence": evidence, "sources": deps, "requirements": ids}
        for key in ids:
            index[key] = checked
    expected = {ident} if ident is not None else entries.keys()
    if not expected <= index.keys():
        raise ValueError("每个台账条目都须有一份可取回的研判；可合用已有选型依据或明确标记缺证")
    return index


def relations(data, entries, *, ident=None):
    result, seen = [], set()
    for row in rows(data, "relations", optional=True):
        source, target, kind = row.get("source"), row.get("target"), row.get("kind")
        if ident is not None and ident not in (source, target):
            continue
        if (
            set(row) != {"source", "target", "kind"}
            or source not in entries
            or target not in entries
            or kind not in KINDS
        ):
            raise ValueError("需求关系须给出合法的 kind 和本版台账中的 source、target")
        endpoints = tuple(sorted((source, target))) if kind in {"duplicates", "conflicts"} else (source, target)
        key = (kind, *endpoints)
        if key in seen or source == target:
            raise ValueError("需求关系不可重复或引用自身")
        seen.add(key)
        if kind in {"conflicts", "supersedes", "withdraws"} and all(
            entries[k]["status"] == "selected" for k in endpoints
        ):
            raise ValueError("冲突、已替代或撤回的一对需求不可同时入选")
        result.append(row)
    conflicts = {key for row in result if row["kind"] == "conflicts" for key in (row["source"], row["target"])}
    superseded = {row["target"] for row in result if row["kind"] in {"supersedes", "withdraws"}}
    for k in entries if ident is None else (ident,):
        if (entries[k]["status"] == "conflict" and k not in conflicts) or (
            entries[k]["status"] == "superseded" and k not in superseded
        ):
            raise ValueError(f"{k} 的冲突或替代处置缺少可回查的需求关系")
    return result


def attach(root, stage, files, ctx):
    if "ledger_items" not in ctx:
        raise ValueError("启用 assessment 须同时提供结构化 ledger")
    data = load(root, stage, files)
    items = ctx["ledger_items"]
    index = assessments(data, stage, items, files)
    ctx["clarifications"] = requirement_clarification.clarifications(data, stage, items)
    links = relations(data, items)
    if any(set(row["sources"]) - ctx["members"].keys() for row in index.values()):
        raise ValueError("研判引用了未知 S0 来源")
    ctx["assessment"], ctx["requirement_relations"] = index, links


def item_detail(root, stage, files, entries, ident):
    data = load(root, stage, files)
    row = assessments(data, stage, entries, files, ident=ident)[ident]
    links = relations(data, entries, ident=ident)
    disposition = requirement_clarification.clarifications(data, stage, entries, ident=ident).get(ident)
    dependencies = set(row["sources"])
    related = set(row["requirements"])
    for link in links:
        related.update((link["source"], link["target"]))
    for key in related:
        dependencies.update(anchor["source"] for anchor in entries[key]["anchors"])
    return row, links, dependencies, disposition
