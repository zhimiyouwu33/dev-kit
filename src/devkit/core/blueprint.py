"""从固定提交投影公开架构视图。阶段批准只由既有 readiness 判断。"""

import hashlib

from devkit.core import blueprint_delivery, blueprint_diagrams, blueprint_impact, blueprint_requirements
from devkit.core.blueprint_records import rows
from devkit.core.blueprint_stages import early
from devkit.runtime import design_readiness as readiness
from devkit.runtime import intake_context, intake_records, intake_store
from devkit.runtime.design_inputs import content, git, inventory

TITLES = (
    "资料与缺件",
    "需求与能力树",
    "全局关系",
    "领域与决定",
    "区域规格",
    "目录与工作区",
    "实现与交接",
    "集成差异",
    "候选验收",
    "发布快照",
)


def section(i):
    return {"id": f"S{i}", "title": TITLES[i], "status": "not-reached", "groups": {}, "evidence": {}, "gaps": []}


def private_digests(root, revision, files):
    digests = set()
    if readiness.START not in files:
        return digests
    data = readiness.read(root, revision, readiness.START, files)
    for item in rows(data, "sources"):
        if "intake" in item:
            try:
                ctx = intake_context.worktree_context(root)
                intake_store.verify(ctx, item["intake"])
                receipt = intake_records.source_record(ctx, item["intake"])
                digests.update(r["sha256"] for r in intake_store.blob_entries(receipt))
            except (OSError, ValueError, TypeError, KeyError) as exc:
                raise ValueError(
                    "无法核验私有收件清单：请在来源所属项目恢复原件与清单后重试，或移除 --include-doc 仅导出摘要"
                ) from exc
    return digests


def snapshot(root, revision, include=()):
    files = inventory(root, revision)
    stages = [section(i) for i in range(10)]
    open_design, protected = early(root, revision, files, stages)
    blueprint_delivery.collect(root, revision, files, stages)
    if not open_design:
        for stage in stages[5:]:
            stage["upstream"] = "not-cleared"
    view = {"schema": "devkit.blueprint/1", "revision": revision, "stages": stages}
    if include:
        documented = {p for stage in stages[2:] for p in stage["evidence"]}
        protected.update(stages[0]["evidence"])
        protected.update(stages[1]["evidence"])
        hidden = {files[p][1] for p in protected if p in files}
        docs = {}
        private = private_digests(root, revision, files)
        for p in sorted(set(include)):
            if (
                p not in documented
                or not p.startswith(
                    ("docs/architecture/", "docs/decisions/", "docs/diagrams/", "docs/requirements/changes/")
                )
                or p.startswith(readiness.BASE + "/")
                or not p.endswith((".md", ".mmd"))
                or files[p][1] in hidden
            ):
                raise ValueError("离线正文仅限明确指定、已引用的公开设计依据；原件和收件材料不支持导出")
            source = content(root, revision, p)
            if hashlib.sha256(source.encode()).hexdigest() in private:
                raise ValueError("此正文与已知私有原件相同，不可嵌入")
            docs[p] = source
        view["documents"] = docs
        diagrams = {p: blueprint_diagrams.describe(source) for p, source in docs.items() if p.endswith(".mmd")}
        if diagrams:
            view["diagrams"] = diagrams
    return view


def build(root, revision, since=None, include=()):
    view = snapshot(root, revision, include)
    if since:
        git(root, "merge-base", "--is-ancestor", since, revision)
        previous = snapshot(root, since)
        delta = {"from": since, "changed": [], "unchanged": []}
        for old, new in zip(previous["stages"], view["stages"], strict=True):
            if old == new:
                delta["unchanged"].append(new["id"])
            else:
                paths = set(old["evidence"]) | set(new["evidence"])
                changed = sorted(p for p in paths if old["evidence"].get(p) != new["evidence"].get(p))
                delta["changed"].append(
                    {"stage": new["id"], "before": old["status"], "after": new["status"], "changed_evidence": changed}
                )
        changed_requirements = set()
        s1 = readiness.BASE + "/s1.toml"
        if any(s1 in item["changed_evidence"] for item in delta["changed"]):
            cover = []
            for ref in (since, revision):
                try:
                    data = readiness.read(root, ref, s1, inventory(root, ref))
                    cover.append(rows(data, "coverage"))
                except (TypeError, ValueError):
                    cover.append([])
            for row in cover[0] + cover[1]:
                if row not in cover[0] or row not in cover[1]:
                    values = row.get("requirements")
                    if isinstance(values, list):
                        changed_requirements.update(v for v in values if isinstance(v, str))
        if any(item["stage"] == "S1" for item in delta["changed"]):
            try:
                old = blueprint_requirements.identities(root, since)
                new = blueprint_requirements.identities(root, revision)
                visible = {row["id"] for v in (view, previous) for row in v["stages"][1]["groups"].get("需求", [])}
                changed_requirements.update(k for k in visible if old.get(k) != new.get(k))
            except (ValueError, OSError, KeyError, TypeError):
                view["stages"][1]["gaps"].append("需求研判差异缺少可核对依据；影响范围需逐项复核")
        delta["areas"] = blueprint_impact.scope(previous, view, delta["changed"], changed_requirements)
        view["delta"] = delta
    return view
