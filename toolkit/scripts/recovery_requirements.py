"""Check the reviewed requirements and owner decision for an opted-in recovery."""

import re
import tomllib

try:
    from .design_inputs import content, git, inventory, meaningful, path_name
except ImportError:
    from design_inputs import content, git, inventory, meaningful, path_name

LAYOUT = "docs/architecture/layout.toml"
OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")


def was_enabled(root, revision):
    # Search reachable changes only. Reused tickets are checked against their own revision.
    if git(root, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise ValueError("浅克隆无法核实历史重大恢复依据，请提供完整可达历史")
    matches = git(root, "log", "--full-history", "-m", "-G", "recovery_change", "--format=%H", revision, "--", LAYOUT)
    for commit in dict.fromkeys(matches.decode().splitlines()):
        if LAYOUT in inventory(root, commit):
            if "recovery_change" in tomllib.loads(content(root, commit, LAYOUT)):
                return True
    return False


def block(root, revision, path, label):
    source = content(root, revision, path)
    sections = re.findall(r"^```" + re.escape(label) + r"\s*\n(.*?)^```[ \t]*$", source, re.M | re.S)
    if len(sections) != 1:
        raise ValueError(f"{path} 需要一个独立的 {label} 记录")
    return tomllib.loads(sections[0])


def earlier(root, submitted, revision):
    if not isinstance(submitted, str) or not OID.fullmatch(submitted) or submitted == revision:
        raise ValueError("重大恢复须引用较早独立提交的完整 SHA")
    if git(root, "rev-parse", "--verify", submitted + "^{commit}").decode().strip() != submitted:
        raise ValueError("重大恢复输入身份不是固定提交")
    git(root, "merge-base", "--is-ancestor", submitted, revision)


def text_value(record, key):
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"重大恢复缺少 {key}")
    return value.strip()


def checked_paths(root, revision, plan, files):
    directory = plan.get("recovery_change")
    if directory is None:
        if was_enabled(root, revision):
            raise ValueError("历史已启用重大恢复，需保留变更依据并定向审核")
        return set()
    directory = path_name(directory)
    if not re.fullmatch(r"(?:docs/requirements|modules/[a-z0-9/-]+)/changes/[a-z0-9-]+", directory):
        raise ValueError("recovery_change 需要已有项目或区域的变更目录")
    if plan["route"] != "existing":
        raise ValueError("重大恢复需要 existing 路线")
    review, proposal = (directory + "/" + p for p in ("review.md", "proposal.md"))
    approval = block(root, revision, proposal, "devkit-requirements-decision")
    text_value(approval, "owner")
    if approval.get("status") != "approved":
        raise ValueError("重大需求决定须明确为 approved")
    text_value(approval, "decision")
    review_rev = approval.get("review_revision")
    earlier(root, review_rev, revision)
    reviewed_files = inventory(root, review_rev)
    if review not in files or reviewed_files.get(review) != files[review]:
        raise ValueError("需求审核已变化，需负责人定向再确认")
    # Bind the decision to its scope at review time; changing route or change folder needs a new review.
    for key in ("route", "recovery_change"):
        if tomllib.loads(content(root, review_rev, LAYOUT)).get(key) != plan.get(key):
            raise ValueError("需求审查与当前恢复范围不符")
    record = block(root, review_rev, review, "devkit-requirements-review")
    if text_value(record, "author") == text_value(record, "reviewer") or record.get("status") != "pass":
        raise ValueError("重大需求需要作者以外的 Reviewer 明确通过")
    text_value(record, "coverage")
    source_rev = record.get("revision")
    earlier(root, source_rev, review_rev)
    inputs = record.get("inputs")
    required = {directory + "/" + name for name in ("delta.md", "coverage.md", "acceptance.md")}
    if not isinstance(inputs, dict) or not required.issubset(inputs):
        raise ValueError("需求送审需固定 delta、coverage 与 acceptance 的实际 Git blob")
    source_files = inventory(root, source_rev)
    for key, oid in inputs.items():
        path = path_name(key)
        fixed = source_files.get(path)
        if path in {review, proposal} or not fixed or fixed[0] not in ("100644", "100755") or fixed[1] != oid:
            raise ValueError(f"重大需求送审对象无效：{path}")
        if reviewed_files.get(path) != fixed or files.get(path) != fixed:
            raise ValueError(f"重大需求输入已变化，需定向独审与确认：{path}")
        if path in required:
            meaningful(content(root, source_rev, path), path)
    return {review, proposal, *inputs}
