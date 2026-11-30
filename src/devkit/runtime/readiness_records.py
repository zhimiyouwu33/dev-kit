"""Read immutable stage records and verify the fingerprints of reviews and source files."""

import hashlib
import json
import tomllib

try:
    from . import readiness_inputs
    from .design_inputs import content, git, inventory, meaningful
    from .recovery_requirements import earlier
except ImportError:
    import readiness_inputs
    from design_inputs import content, git, inventory, meaningful
    from recovery_requirements import earlier

BASE = "docs/architecture/readiness"
START = BASE + "/s0.toml"
RESULTS = {"pass", "revise", "insufficient", "blocked"}


def enabled(root, revision, files):
    if START in files:
        return True
    if git(root, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise ValueError("浅克隆未见当前启用记录，无法核实以往是否启用；要裁决施工门禁需完整可达历史")
    return bool(git(root, "log", "-1", "--full-history", "--format=%H", revision, "--", START).strip())


def read(root, revision, path, files):
    readiness_inputs.regular(files, path)
    return tomllib.loads(content(root, revision, path))


def fixed_at(root, revision, pins):
    objects = inventory(root, revision)
    for path, oid in pins.items():
        if not path.startswith("intake:") and objects.get(path) not in {("100644", oid), ("100755", oid)}:
            raise ValueError(f"固定送审输入已变化：{path}")
    return objects


def fingerprint(pins):
    return hashlib.sha256(json.dumps(pins, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def check_review(root, revision, files, pins, record, path, fp, author):
    submitted = record.get("revision")
    earlier(root, submitted, revision)
    fixed_at(root, submitted, pins)
    reviewer = readiness_inputs.field(record, "reviewer")
    if reviewer.casefold() == author.strip().casefold():
        raise ValueError("阶段须由作者之外的 Reviewer 独立审查")
    if record.get("fingerprint") != fp:
        raise ValueError("阶段内容、原文或上游决定已变化，需重新独审")
    outcome = record.get("result")
    if outcome not in RESULTS:
        raise ValueError("独审结果须为 pass / revise / insufficient / blocked")
    report = {}
    for p in readiness_inputs.labels(record, "evidence"):
        if p in pins or p.startswith(BASE + "/") and p.endswith(".toml"):
            raise ValueError("请提供独立审核正文，不可自引用阶段记录或送审输入")
        report[p] = readiness_inputs.regular(files, p)
        meaningful(content(root, revision, p), p)
    return {path: files[path][1], **report}, outcome
