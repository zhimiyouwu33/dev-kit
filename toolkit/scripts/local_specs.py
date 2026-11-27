"""Opt-in SPEC projection: only immutable, area-owned change references leave public identity."""

import hashlib
import re
import tomllib

try:
    from .design_inputs import content, git, inventory, linked_inputs, meaningful, path_name, strings
except ImportError:
    from design_inputs import content, git, inventory, linked_inputs, meaningful, path_name, strings

MARK = "\n## 已验局部增量\n"
HASH = r"(?:[0-9a-f]{40}|[0-9a-f]{64})"


def policy(plan, mapping, files):
    specs = plan.get("local_specs", {})
    if not isinstance(specs, dict) or set(specs) - mapping.keys():
        raise ValueError("local_specs 只能登记已确认叶节点")
    protected = set()
    for node, spec in specs.items():
        if not isinstance(spec, dict) or not {"checks", "public_sources"} <= spec.keys() <= {
            "checks",
            "public_sources",
            "private_sources",
        }:
            raise ValueError("局部规格必须显式固定公共实现边界和验收")
        for key in ("checks", "public_sources"):
            protected.update(path_name(p) for p in strings(spec[key], key))
        private = {path_name(p) for p in strings(spec.get("private_sources", []), "private_sources", empty=True)}
        module = f"modules/{node}"
        domains = [module, *mapping[node]]
        for p in private:
            if not any(p.startswith(d + "/") or p == d for d in domains) or files.get(p, ("",))[0] not in {
                "100644",
                "100755",
            }:
                raise ValueError(f"私有实现必须是写域内已审的普通文件：{p}")
        for p in files:
            if any(p.startswith(d + "/") or p == d for d in domains):
                if p in {module + "/spec/SPEC.md", module + "/INDEX.md", module + "/CHANGELOG.md"} or (
                    p.startswith((module + "/changes/", module + "/memory/")) and p.endswith((".md", "/.gitkeep"))
                ):
                    continue
                if p not in private:
                    protected.add(p)
    return specs, protected


def documents(root, revision, node):
    path = f"modules/{node}/spec/SPEC.md"
    raw = content(root, revision, path)
    public, mark, appendix = raw.partition(MARK)
    confirmed = []
    if mark:
        rows = appendix.splitlines()
        if not rows or len(rows) != len(set(rows)):
            raise ValueError(f"局部 SPEC 引用为空或重复：{path}")
        for row in rows:
            expr = rf"- ({HASH}):(modules/{re.escape(node)}/changes/(?:archive/)?[a-z0-9-]+/delta.md)"
            match = re.fullmatch(expr, row)
            if not match:
                raise ValueError(f"局部与公共表述混杂，需独审：{path}")
            sha, delta = match.groups()
            git(root, "merge-base", "--is-ancestor", sha, revision)
            files = inventory(root, sha)
            folder = delta.rsplit("/", 1)[0]
            for name in ("proposal.md", "delta.md", "tasks.md"):
                entry = folder + "/" + name
                if files.get(entry, ("",))[0] not in ("100644", "100755"):
                    raise ValueError(f"增量证据缺失：{sha}:{entry}")
                meaningful(content(root, sha, entry), entry)
                if linked_inputs(root, sha, entry):
                    raise ValueError("局部增量引用其他输入，转回公共审核")
            proposal = content(root, sha, folder + "/proposal.md")
            if not re.search(r"^- 状态：已确认\s*$", proposal, re.M) or not re.search(
                r"^- 确认：[ \t]*\S", proposal, re.M
            ):
                raise ValueError("增量仍是草稿或缺少区域确认")
            confirmed.append((sha, folder))
    return public, confirmed


def project(root, revision, node):
    public, _ = documents(root, revision, node)
    return hashlib.sha256(public.encode()).hexdigest()


def authorized_changes(root, revision, approval_revision, plan, review):
    named = set()
    if not plan.get("local_specs"):
        return named
    before, after = inventory(root, approval_revision), inventory(root, revision)
    reviewer = tomllib.loads(content(root, revision, review))
    for node, meta in plan["local_specs"].items():
        _, revisions = documents(root, revision, node)
        outcomes = {}
        for anchor, folder in revisions:
            # A writing branch cannot invent the approval for its own candidate changes.
            git(root, "merge-base", "--is-ancestor", anchor, "refs/heads/main")
            tasks = content(root, anchor, folder + "/tasks.md")
            for path, blob in re.findall(rf"^- 已核私有成果：([^\s]+) ({HASH})$", tasks, re.M):
                outcomes[path_name(path)] = blob
        for path in meta.get("private_sources", []):
            approvals = reviewer.get("implementation_review", [])
            matches = [
                row
                for row in approvals
                if isinstance(row, dict)
                and (row.get("node"), row.get("path"), row.get("after")) == (node, path, after[path][1])
            ]
            if before.get(path) != after.get(path) or matches:
                if after[path] != (before[path][0], outcomes.get(path)):
                    raise ValueError(f"私有成果 {path} 未在已确认增量中固定；需区域复核")
                if len(matches) != 1:
                    raise ValueError(f"源码可能影响公共行为；需对 {path} 的准确新旧成果定点独审")
                for case in strings(matches[0].get("cases"), "独审指定的必跑边界用例"):
                    file, _, name = case.partition("::")
                    if file not in meta["checks"] or not re.fullmatch(r"test_[A-Za-z0-9_]+", name):
                        raise ValueError("局部实现独审须引用已固定检查文件中的具名测试")
                    named.add(case)
    return named


def identity(root, rev, plan, nodes=None):
    files = inventory(root, rev)
    return {
        n: {"spec": files[f"modules/{n}/spec/SPEC.md"][1], "checks": {p: files[p][1] for p in meta["checks"]}}
        for n, meta in plan.get("local_specs", {}).items()
        if nodes is None or n in nodes
    }


def public_links(root, revision, paths, files, explicit, review):
    pending = list(paths | ({review} if review in files else set()))
    seen = set()
    if review in files:
        evidence = tomllib.loads(content(root, revision, review)).get("evidence_files", [])
        for ev in strings(evidence, "evidence_files", empty=True):
            # Review evidence is separately hashed; don't introduce a fingerprint cycle.
            explicit.add(ev)
            pending.append(ev)
    while pending:
        source = pending.pop()
        if source in seen:
            continue
        seen.add(source)
        for ref in linked_inputs(root, revision, source):
            links = {ref} if ref in files else {n for n in files if n.startswith(ref + "/")}
            if not links:
                raise ValueError(f"设计引用缺失：{source} → {ref}")
            explicit.update(links)
            paths.update(links)
            pending.extend(links - seen)


def pin_implementations(root, revision, files, areas, review, fixed):
    # Cold approval at a changed HEAD must not re-bless a previously unreviewed helper.
    data = tomllib.loads(content(root, revision, review)) if areas and review in files else {}
    for area, meta in areas.items():
        for path in meta.get("private_sources", []):
            actual = files[path][1]
            matches = [
                row
                for row in data.get("implementation_review", [])
                if isinstance(row, dict)
                and (row.get("node"), row.get("path"), row.get("after")) == (area, path, actual)
            ]
            if len(matches) > 1 or (matches and not re.fullmatch(HASH, str(matches[0].get("before", "")))):
                raise ValueError("实现独审的原成果或范围不唯一")
            fixed.setdefault(path, [files[path][0], matches[0]["before"] if matches else actual])


def proof(root, revision, approval, plan):
    return {
        "revision": git(root, "rev-parse", "--verify", revision + "^{commit}").decode().strip(),
        "approval": approval,
        "local": identity(root, revision, plan),
    }
