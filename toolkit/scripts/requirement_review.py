"""Check adopted review topics and detect removal of the opt-in from reachable history."""

import tomllib

try:
    from .design_inputs import git
    from .readiness_structure import field, labels, rows
except ImportError:
    from design_inputs import git
    from readiness_structure import field, labels, rows

S1 = "docs/architecture/readiness/s1.toml"
TOPICS = {1: ("Q1", "Q2"), 2: ("Q3",)}
OUTCOMES = {"pass", "revise", "insufficient", "blocked"}


def adoption(root, revision, stage):
    if "assessment" in stage:
        return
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
        if "assessment" in old:
            raise ValueError("历史已采用完整研判流程，本版缺少 S1 assessment；恢复依据后重新送审")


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
