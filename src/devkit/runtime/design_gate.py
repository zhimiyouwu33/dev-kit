"""固定设计输入、独立审核与批准。只读取指定提交的 Git 对象。"""

import hashlib
import json
import tomllib

try:
    from . import brownfield_gate, local_reviews, local_specs, ownership, recovery_requirements, run_tests, treelib
    from .design_inputs import content, git, inventory, linked_inputs, meaningful, path_name, strings
except ImportError:
    import brownfield_gate
    import local_reviews
    import local_specs
    import ownership
    import recovery_requirements
    import run_tests
    import treelib
    from design_inputs import content, git, inventory, linked_inputs, meaningful, path_name, strings

LAYOUT = "docs/architecture/layout.toml"
OVERVIEW = "docs/architecture/00-overview.md"
TREE = "docs/architecture/tree.md"
REVIEW = "docs/architecture/design-review.toml"
REQUIRED = ("architecture", "flow", "policy", "scope")


def snapshot(root, revision):
    files = inventory(root, revision)
    plan = tomllib.loads(content(root, revision, LAYOUT))
    if (
        plan.get("route") not in ("new", "existing")
        or not isinstance(plan.get("author"), str)
        or not plan["author"].strip()
    ):
        raise ValueError("layout.toml 需声明 route（new/existing）与 author")
    target = [path_name(p) for p in strings(plan.get("targets"), "targets")]
    shared = [path_name(p) for p in strings(plan.get("shared"), "shared", empty=True)]
    mapping = ownership.load(root, revision)
    nodes, status = treelib.parse_tree_text(content(root, revision, TREE))
    expected = {
        n.id
        for n in nodes
        if not n.all_deps and n.type != "集成" and not any(m.id.startswith(n.id + "/") for m in nodes)
    }
    if mapping is None:
        if plan["route"] == "existing":
            raise ValueError("存量项目需要显式 ownership.toml")
        mapping = {node: [] for node in expected}
    if not expected or status != "已确认" or set(mapping) != expected:
        raise ValueError("已确认的拆分树与叶节点写域不一致")
    for node in mapping:
        for p in ownership.roots(mapping, node):
            if any(ownership.under(s, p) or ownership.under(p, s) for s in shared):
                raise ValueError(f"共享路径与区域写域冲突：{p}")
    known_roots = shared + [p for node in mapping for p in ownership.roots(mapping, node)]
    for p in target:
        if not any(ownership.under(p, k) for k in known_roots):
            raise ValueError(f"目标路径没有明确所有者：{p}")
    paths = {LAYOUT, OVERVIEW, TREE, "docs/engineering.md", "toolkit/agents.toml"}
    if ownership.CONFIG in files:
        paths.add(ownership.CONFIG)
    roles = REQUIRED + (("migration", "as_is") if plan["route"] == "existing" else ())
    check_files = strings(plan.get("boundary_tests", []), "boundary_tests", empty=not plan.get("public_edges"))
    if len(expected) > 1 and not check_files:
        reason = plan.get("boundary_exemption")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("多个施工区域须登记 boundary_tests，或在 boundary_exemption 说明未覆盖范围和原因")
        meaningful(reason, "boundary_exemption")
    paths.update(path_name(p) for p in check_files)
    paths.update(path_name(p) for p in strings(plan.get("candidate_tests", []), "candidate_tests", empty=True))
    source = brownfield_gate.store(root) / "source.json"
    declared = plan.get("source_revision")
    if declared is not None:
        if plan["route"] != "existing" or declared != ownership.commit(root, declared):
            raise ValueError("source_revision 需要可达存量来源的完整提交")
        git(root, "merge-base", "--is-ancestor", declared, revision)
    if source.exists():
        if plan["route"] != "existing":
            raise ValueError("接管副本需按 existing 路线登记现状与迁移")
        origin = json.loads(source.read_text())["revision"]
        git(root, "merge-base", "--is-ancestor", origin, revision)
        if declared and declared != origin:
            raise ValueError("声明的来源与接管原件不符")
        plan["source_revision"] = origin
    paths.update(path_name(plan.get(k)) for k in roles)
    scope = plan["scope"]
    if scope not in files:
        children = {p for p in files if p.startswith(scope + "/")}
        if not children:
            raise ValueError(f"验收范围为空：{scope}")
        paths.remove(scope)
        paths.update(children)
    paths.update(path_name(p) for p in strings(plan.get("inputs", []), "inputs", empty=True))
    areas, pins = local_specs.policy(plan, mapping, files)
    paths.update(pins)
    # Direct references by any public input (including a SPEC, reviewer or test) are public.
    paths.update(recovery_requirements.checked_paths(root, revision, plan, files))
    explicit = paths.copy()
    paths.update(f"modules/{n.id}/spec/SPEC.md" for n in nodes if not n.all_deps and n.type != "集成")
    for name in files:
        if name.startswith(("contracts/", "toolkit/upstream/", "docs/decisions/")) and not name.startswith(
            ("contracts/_", "docs/decisions/_")
        ):
            paths.add(name)
    # 总蓝图或专项视图链接的本地文件也是审核依据，不能仅固定链接文本。
    views = {OVERVIEW, TREE, *(plan[k] for k in roles if k != "scope")}
    for view in views:
        for linked in linked_inputs(root, revision, view):
            if linked in files:
                paths.add(linked)
                explicit.add(linked)
            else:
                children = {p for p in files if p.startswith(linked + "/")}
                if not children:
                    raise ValueError(f"设计引用缺失：{view} → {linked}")
                paths.update(children)
                explicit.update(children)
    if areas:
        local_specs.public_links(root, revision, paths, files, explicit, REVIEW)
    fixed = {}
    for p in paths:
        if p == REVIEW or p not in files or files[p][0] not in ("100644", "100755"):
            raise ValueError(f"需要独立的、已提交的普通设计文件：{p}")
        fixed[p] = files[p][1]
        for area in areas:
            if p == f"modules/{area}/spec/SPEC.md" and p not in explicit:
                fixed[p] = local_specs.project(root, revision, area)
        if (
            p in (OVERVIEW, TREE)
            or (p.startswith("modules/") and (p not in pins or p.endswith("/spec/SPEC.md")))
            or p in [plan[k] for k in roles]
        ):
            meaningful(content(root, revision, p), p)
    local_specs.pin_implementations(root, revision, files, areas, REVIEW, fixed)
    fingerprint = hashlib.sha256(json.dumps([fixed, plan.get("source_revision")], sort_keys=True).encode()).hexdigest()
    return plan, fixed, fingerprint


def applies(root, revision):
    return (
        storage(root).exists()
        or LAYOUT in inventory(root, revision)
        or recovery_requirements.was_enabled(root, revision)
    )


def storage(root):
    return brownfield_gate.store(root).parent / "design" / "approval.json"


def review(root, revision, plan, fingerprint, approved_at=None):
    data = tomllib.loads(content(root, revision, REVIEW))
    if inventory(root, revision).get(REVIEW, ("",))[0] not in ("100644", "100755"):
        raise ValueError("独立审核必须是普通文件")
    reviewer = data.get("reviewer")
    if not isinstance(reviewer, str) or not reviewer.strip() or reviewer.strip() == plan["author"].strip():
        raise ValueError("需独立 Reviewer 对固定草案审查")
    if data.get("fingerprint") != fingerprint or any(data.get(k) != "pass" for k in ("specification", "engineering")):
        raise ValueError("设计审查过期或规格、工程尚未双通过；需对受影响成果独审")
    strings(data.get("evidence"), "独立审查 evidence")
    objects = inventory(root, revision)
    sources = [REVIEW, *(path_name(p) for p in strings(data.get("evidence_files"), "审核依据 evidence_files"))]
    if REVIEW in sources[1:]:
        raise ValueError("审核依据不可自我引用")
    for path in sources:
        if path not in objects or objects[path][0] not in ("100644", "100755"):
            raise ValueError(f"缺少已提交的审核依据：{path}")
    if approved_at and plan.get("local_specs"):
        objects[REVIEW] = local_reviews.public_review_object(root, revision, approved_at, REVIEW, plan, data, objects)
    return hashlib.sha256(json.dumps([(p, objects[p][1]) for p in sources]).encode()).hexdigest()


def require(root, revision, *, transition_from=None):
    plan, _, fp = snapshot(root, revision)
    try:
        approval = json.loads(storage(root).read_text())
    except FileNotFoundError as exc:
        raise ValueError("缺少设计批准，请先执行 devkit design approve") from exc
    evidence = review(root, revision, plan, fp, approval["revision"])
    if (approval.get("fingerprint"), approval.get("review")) != (fp, evidence):
        raise ValueError("批准的设计输入或独立审核已变化")
    git(root, "merge-base", "--is-ancestor", approval["revision"], revision)
    if approval.get("baseline") is not None:
        recorded = json.loads((brownfield_gate.store(root) / "approval.json").read_text())
        if recorded != approval["baseline"]:
            raise ValueError("行为基线批准与设计批准不匹配")
    plan["_case_ids"] = local_reviews.authorized_changes(
        root, revision, approval["revision"], plan, REVIEW, transition_from
    )
    return plan, approval


def reconcile(root, revision):
    plan, receipt = require(root, revision)
    actual = inventory(root, revision)
    for p in strings(plan.get("retire", []), "retire", empty=True):
        if any(ownership.under(f, path_name(p)) for f in actual):
            raise ValueError(f"候选仍含批准退役路径：{p}")
    for path in [*plan["targets"], *(path_name(p) for p in strings(plan.get("retain", []), "retain", empty=True))]:
        if not any(ownership.under(f, path) for f in actual):
            raise ValueError(f"候选尚未实现目标路径：{path}")
    existing = inventory(root, receipt["revision"])
    # 退役须在批准基点存在，避免拼错路径产生虚假回执。
    for path in plan.get("retire", []):
        if not any(ownership.under(f, path) for f in existing):
            raise ValueError(f"退役路径不在批准基点：{path}")
    mapping = ownership.load(root, revision) or {}
    allowed = [*plan["targets"], *plan["shared"], *(f"modules/{node}" for node in mapping)]
    for path in actual.keys() - existing.keys():
        if not any(ownership.under(path, scope) for scope in allowed):
            raise ValueError(f"候选新增路径偏离已批准布局：{path}")


def ready_path(root, revision):
    return storage(root).parent / "baselines" / (ownership.commit(root, revision) + ".json")


def require_ready(root, revision):
    plan, approval = require(root, revision)
    try:
        receipt = json.loads(ready_path(root, revision).read_text())
    except FileNotFoundError as exc:
        raise ValueError("该提交缺少运行回执，请执行 devkit design verify") from exc
    expected = proof(root, revision, approval, plan)
    if receipt != expected:
        raise ValueError("运行基线与当前设计批准不一致")
    return plan


proof = local_specs.proof


def local_checks(root, plan):
    scopes = {scope for area in plan.get("local_specs", {}).values() for scope in area["checks"]}
    reports = run_scopes(root, sorted(scopes), strict=True)
    reports.extend(run_tests.named_cases(root, plan.get("_case_ids", set())))
    return reports


def run_scopes(root, scopes, *, strict=False):
    reports = []
    for scope in scopes:
        result = run_tests.run(root, [scope], case_scope=scope)
        print("\n".join(result.lines))
        if result.code or not (result.counts or {}).get("passed") or (strict and result.counts["skipped"]):
            raise ValueError(f"共同旅程或源码边界未通过：{scope}")
        reports.append({"scope": scope, "counts": result.counts, "output": result.lines})
    return reports


def check_journeys(root, plan):
    run_scopes(root, [*plan.get("boundary_tests", []), plan["scope"]])


def check_delivery(root, revision):
    reconcile(root, revision)
    plan, _ = require(root, revision)
    local_checks(root, plan)
    check_journeys(root, plan)
    run_scopes(root, plan.get("candidate_tests", []))
