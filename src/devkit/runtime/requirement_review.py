"""Check adopted review topics and detect removal of the opt-in from reachable history."""

import os
import tomllib
from contextlib import suppress

try:
    from .design_inputs import git, path_name
    from .readiness_structure import field, labels, rows
except ImportError:
    from design_inputs import git, path_name
    from readiness_structure import field, labels, rows

S1 = "docs/architecture/readiness/s1.toml"
TOPICS = {1: ("Q1", "Q2"), 2: ("Q3",)}
OUTCOMES = {"pass", "revise", "insufficient", "blocked"}


def stage_history(root, revision):
    # A merge may discard the adopted record. Inspect every reachable S1
    # blob on the revision's ancestry, including each side of a merge.
    if git(root, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise ValueError("浅克隆无法核实完整流程的采用历史；请取回完整可达历史")
    history = git(
        root,
        "log",
        "--full-history",
        "-m",
        "--root",
        "--raw",
        "--no-abbrev",
        "--no-renames",
        "--format=",
        revision,
        "--",
        S1,
    )
    blobs = set()
    for row in history.splitlines():
        if row.startswith(b":"):
            mode, newmode, before, after, _status = row.partition(b"\t")[0][1:].split()
            for perm, blob in ((mode, before), (newmode, after)):
                if perm in (b"100644", b"100755"):
                    blobs.add(blob.decode())
    for oid in blobs:
        try:
            old = tomllib.loads(git(root, "cat-file", "blob", oid).decode())
        except (UnicodeDecodeError, tomllib.TOMLDecodeError):
            continue
        yield old


def adoption(root, revision, stage):
    if "clarification_policy" in stage:
        if stage["clarification_policy"] != "v1" or "assessment" not in stage or "ledger" not in stage:
            raise ValueError("clarification_policy 须为 v1，并同时提供 ledger 与 assessment")
        return
    for old in stage_history(root, revision):
        if old.get("clarification_policy") == "v1":
            raise ValueError("历史已采用澄清门禁 v1，请恢复 S1 clarification_policy 与澄清记录")
        if "assessment" in old and "assessment" not in stage:
            raise ValueError("历史已采用完整研判流程，本版缺少 S1 assessment；恢复依据后重新送审")


def retained_ids(root, revision, current, *, scoped=False):
    """Keep registered IDs and explicit questions on both parents without reopening S0."""
    no_question = {key for key, row in current.items() if row["status"] == "not-needed"}
    if scoped and not no_question:
        return
    paths = {S1}
    for stage in stage_history(root, revision):
        if stage.get("clarification_policy") == "v1":
            for key in ("assessment", "ledger"):
                with suppress(ValueError):  # A repaired malformed path never named a fixed index.
                    paths.add(path_name(stage.get(key)))

    # Only inspect commits which changed the S1 manifest or one of its indexes.
    revisions = git(root, "log", "--full-history", "-m", "--format=%H", revision, "--", *sorted(paths))
    cache = {}

    def record(oid):
        if oid not in cache:
            try:
                cache[oid] = tomllib.loads(git(root, "cat-file", "blob", oid).decode())
            except (UnicodeDecodeError, tomllib.TOMLDecodeError):
                cache[oid] = {}
        return cache[oid]

    seen = set()
    for rev in dict.fromkeys(revisions.decode().splitlines()):
        objects = {}
        for line in git(root, "ls-tree", "-z", rev, "--", *sorted(paths)).split(b"\0"):
            meta, _, name = line.partition(b"\t")
            if meta.startswith((b"100644 blob ", b"100755 blob ")):
                objects[os.fsdecode(name)] = meta.split()[2].decode()
        if S1 not in objects:
            continue
        stage = record(objects[S1])
        if stage.get("clarification_policy") != "v1":
            continue
        if not all(isinstance(stage.get(k), str) for k in ("assessment", "ledger")):
            continue
        study, ledger = (objects.get(stage[k]) for k in ("assessment", "ledger"))
        if not study or not ledger or (study, ledger) in seen:
            continue
        seen.add((study, ledger))
        items = record(ledger).get("items", [])
        if not isinstance(items, list):
            continue
        registered = {i["id"] for i in items if isinstance(i, dict) and isinstance(i.get("id"), str)}
        missing = set() if scoped else registered - current.keys()
        reclassified = registered & no_question
        if not missing and not reclassified:
            continue
        prior_rows = record(study).get("clarifications", [])
        if not isinstance(prior_rows, list):
            continue
        for row in prior_rows:
            if isinstance(row, dict) and isinstance(row.get("requirements"), list):
                ids = {key for key in row["requirements"] if isinstance(key, str)}
                if ids & missing:
                    raise ValueError("历史已登记的澄清 ID 已丢失；恢复条目并以台账处置记录修订或撤回")
                if row.get("status") == "awaiting-user" and (affected := ids & reclassified):
                    key = min(affected)
                    raise ValueError(f"{key} 曾有待答问题；恢复 awaiting-user 或以裁决记录 resolved / deferred")


def topics(stage, record, result, ctx):
    if "assessment" not in ctx or stage not in TOPICS:
        return
    expected = set(TOPICS[stage])
    outcomes = {}
    topic_rows = rows(record, "topics")
    evidence = set(record["evidence"])
    for topic in topic_rows:
        name = field(topic, "id")
        outcome = field(topic, "result")
        if name in outcomes or name not in expected or outcome not in OUTCOMES:
            raise ValueError("各独审主题须唯一且给出有效结论")
        field(topic, "counterexample")
        if not set(labels(topic, "evidence")) <= evidence:
            raise ValueError("分题 evidence 必须在本次固定独审正文内")
        outcomes[name] = outcome
    if outcomes.keys() != expected:
        raise ValueError("本阶段须分别核对 " + "、".join(sorted(expected)))
    if result not in outcomes.values() or (result == "pass" and set(outcomes.values()) != {"pass"}):
        raise ValueError("阶段总裁决须与独审分题结果一致，通过须全部主题通过")
