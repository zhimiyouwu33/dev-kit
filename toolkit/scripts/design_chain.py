"""Validate the adopted S2 design and its links to S3 owners and S4 specifications."""

from graphlib import CycleError, TopologicalSorter

try:
    from .design_inputs import path_name
    from .readiness_structure import field, hierarchy, labels, rows
except ImportError:
    from design_inputs import path_name
    from readiness_structure import field, hierarchy, labels, rows


def indexed(entries):
    result = {}
    for entry in entries:
        ident = field(entry, "id")
        if ident in result:
            raise ValueError(f"重复标识 {ident}")
        result[ident] = entry
    return result


def references(row, key, valid, *, empty=False):
    values = set(labels(row, key, empty=empty))
    if not values <= valid:
        raise ValueError(f"{key} 有未知引用：{'、'.join(sorted(values - valid))}")
    return values


def effective_capabilities(draft, changes):
    """Apply a single revision per ID to the frozen S1 draft without mutating it."""
    nodes = indexed(draft)
    for key, change in indexed(changes).items():
        action = field(change, "op")
        field(change, "reason")
        if action == "remove" and key in nodes:
            if set(change) != {"id", "op", "reason"}:
                raise ValueError("remove 只接受 id/op/reason")
            del nodes[key]
        elif (action == "add" and key not in nodes) or (action == "replace" and key in nodes):
            nodes[key] = {k: v for k, v in change.items() if k not in {"op", "reason"}}
        else:
            raise ValueError(f"无效的能力树变更 {action} {key}")
    entries = list(nodes.values())
    hierarchy(entries, set(nodes))
    return entries


def global_design(data, ctx):
    if field(data, "capability_base") != ctx["capability_base"]:
        raise ValueError("capability_base 须绑定获准 S1 文件的 Git blob")
    features = effective_capabilities(ctx["draft_capabilities"], rows(data, "capability_changes", optional=True))
    known = {f["id"] for f in features}
    covered = set()
    for node in features:
        for key in ("title", "basis", "necessity", "priority", "maturity"):
            field(node, key)
        if field(node, "tier") not in {"basic", "common", "advanced", "niche", "unknown"}:
            raise ValueError("tier 须为 basic/common/advanced/niche/unknown")
        if field(node, "kind") not in {"capability", "feature"}:
            raise ValueError("kind 须为 capability/feature")
        deps = references(node, "depends_on", known, empty=True)
        if node["id"] in deps:
            raise ValueError("能力不可依赖自身")
        covered |= references(node, "requirements", ctx["requirements"], empty=node["kind"] == "capability")
    try:
        TopologicalSorter({node["id"]: node["depends_on"] for node in features}).prepare()
    except CycleError as exc:
        raise ValueError("功能依赖包含循环：" + " → ".join(exc.args[1])) from exc
    constraints = indexed(rows(data, "constraints", optional=True))
    for item in constraints.values():
        field(item, "acceptance")
        covered |= references(item, "requirements", ctx["requirements"])
    if covered != ctx["requirements"]:
        raise ValueError("获选需求须逐项映射到功能或横向约束")
    interfaces = indexed(rows(data, "relationships"))
    components = set(labels(data, "components"))
    for interface in interfaces.values():
        if field(interface, "writer") not in components:
            raise ValueError("接口权威状态写者须为已登记组件")
        references(interface, "requirements", ctx["requirements"])
    for step in rows(data, "failure_sequence"):
        if field(step, "interface") not in interfaces:
            raise ValueError("异常时序须引用已登记接口")
        field(step, "event")
        field(step, "recovery")
    ctx.update(features=indexed(features), interfaces=interfaces)


def scope_design(data, ctx):
    areas = indexed(rows(data, "areas", optional=True))
    shared = indexed(rows(data, "shared", optional=True))
    owners = {}
    area_interfaces = {key: set() for key in areas}
    area_requirements = {key: set(row["requirements"]) for key, row in areas.items()}
    for records, common in ((areas, False), (shared, True)):
        for key, row in records.items():
            participants = references(row, "participants", set(areas), empty=True) if common else {key}
            if common and areas and row.get("interfaces") and not participants:
                raise ValueError("公共接口须列出涉及的已登记区域")
            for area in participants:
                area_requirements[area].update(row["requirements"])
            for interface in references(row, "interfaces", set(ctx["interfaces"]), empty=True):
                if interface in owners:
                    raise ValueError("接口只能有一个主责记录")
                owners[interface] = key
                for area in participants:
                    area_interfaces[area].add(interface)
                    area_requirements[area].update(ctx["interfaces"][interface]["requirements"])
    if set(owners) != set(ctx["interfaces"]):
        raise ValueError("每个目标接口都需要可回查的主责")
    domains = rows(data, "domains", optional=True)
    assigned = set()
    for domain in domains:
        for key in ("reason", "alternative", "reconsider_if"):
            field(domain, key)
        if not domain.get("areas") and not domain.get("shared"):
            raise ValueError("逻辑领域须关联本轮工程区或公共责任")
        abilities = references(domain, "capabilities", set(ctx["features"]), empty=True)
        if assigned & abilities:
            raise ValueError("同一能力出现多个逻辑主责")
        assigned |= abilities
        routed = set().union(*(area_requirements[a] for a in domain["areas"]))
        for shared_id in domain.get("shared", []):
            routed.update(shared[shared_id]["requirements"])
        for ident in abilities:
            if not set(ctx["features"][ident]["requirements"]) <= routed:
                raise ValueError("能力关联需求未到达该逻辑领域的责任区或公共契约")
    if assigned != set(ctx["features"]):
        raise ValueError("每项能力须映射到一个逻辑主责")
    ctx.update(area_interfaces=area_interfaces, area_requirements=area_requirements)


def validate(stage, data, files, ctx, area):
    if stage == 1:
        ctx["draft_capabilities"] = rows(data, "capabilities", optional=True)
        ctx["capability_base"] = files["docs/architecture/readiness/s1.toml"][1]
    elif stage == 2:
        global_design(data, ctx)
    elif stage == 3:
        scope_design(data, ctx)
    elif stage == 4:
        if set(labels(data, "interfaces", empty=True)) != ctx["area_interfaces"][area]:
            raise ValueError("区域规格须覆盖本区获准的全部接口")
        if set(labels(data, "requirements", empty=True)) != ctx["area_requirements"][area]:
            raise ValueError("区域规格与获准需求范围不一致")
        for target in labels(data, "target_paths"):
            path_name(target)
