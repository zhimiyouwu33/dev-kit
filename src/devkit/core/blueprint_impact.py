"""依据两版真实需求归属及依赖定位复核范围；无法归属时保留未知。"""


def different(old, new, key):
    left = {r[key]: r for r in old if isinstance(r.get(key), str)}
    right = {r[key]: r for r in new if isinstance(r.get(key), str)}
    return {k for k in left.keys() | right.keys() if left.get(k) != right.get(k)}


def scope(previous, current, changes, changed_requirements):
    before, after = previous["stages"], current["stages"]
    areas, direct, downstream, unknown = set(), {}, {}, set()
    requirement_routes, dependents = {}, {}

    def route(requirements, targets, reason):
        for req in requirements:
            requirement_routes.setdefault(req, set()).update((target, reason) for target in targets)

    def entries(stages, i, name):
        return stages[i]["groups"].get(name, [])

    for stages in (before, after):
        for area in entries(stages, 3, "工程责任区"):
            key = area.get("id")
            if not isinstance(key, str):
                continue
            areas.add(key)
            route(area.get("requirements", []), [key], "工程主责")
            for target in area.get("depends_on", []):
                dependents.setdefault(target, set()).add(key)
    for stages in (before, after):
        for item in entries(stages, 3, "公共责任"):
            route(
                item.get("requirements", []),
                item.get("participants") or [None],
                f"公共责任 {item.get('id', item.get('owner', ''))} 的参与方",
            )

    domain_areas, domain_users = {}, {}
    for stages in (before, after):
        shared = {r.get("id"): r.get("participants", []) for r in entries(stages, 3, "公共责任")}
        for domain in entries(stages, 3, "逻辑领域树"):
            key = domain.get("id")
            if not isinstance(key, str):
                continue
            targets = domain_areas.setdefault(key, set())
            engineering = domain.get("areas", [])
            services = domain.get("shared", [])
            targets.update(engineering)
            requirements = domain.get("requirements", [])
            route(requirements, engineering, f"参与逻辑领域 {key} 的工程区")
            if not engineering and not services:
                route(requirements, [None], f"逻辑领域 {key} 尚未映射到工程区或公共责任")
            for service in services:
                participants = shared.get(service, [])
                targets.update(participants)
                route(requirements, participants or [None], f"逻辑领域 {key} 引用公共责任 {service} 的参与方")
            for dep in domain.get("depends_on", []):
                domain_users.setdefault(dep, set()).add(key)
    for domain, users in domain_users.items():
        for target in domain_areas.get(domain, set()):
            for user in users:
                dependents.setdefault(target, set()).update(domain_areas.get(user, set()) - {target})

    def flag(target, reason):
        if target in areas:
            direct.setdefault(target, set()).add(reason)
        else:
            unknown.add(reason)

    for change in changes:
        i = int(change["stage"][1:])
        paths = change["changed_evidence"]
        if not paths and not (i == 1 and changed_requirements):
            continue
        if i == 1:
            requirements = set(changed_requirements)
            for group in ("需求", "来源覆盖", "能力树"):
                left, right = entries(before, i, group), entries(after, i, group)
                for item in left + right:
                    if item not in left or item not in right:
                        requirements.update([item["id"]] if group == "需求" else item.get("requirements", []))
            for req in requirements:
                for target, relation in requirement_routes.get(req) or {(None, "尚无工程责任映射")}:
                    flag(target, f"S1 需求 {req} 的来源或能力变化：{relation}")
            if not requirements:
                unknown.add("S1 输入变化，未定位到具体需求")
        elif i == 2:
            left, right = entries(before, i, "未决问题"), entries(after, i, "未决问题")
            for r in left + right:
                if r not in left or r not in right:
                    flag(r.get("scope"), "S2 未决问题变化")
            localized = False
            for group in ("有效功能树", "横向约束", "组件关系", "目标失败时序"):
                previous_rows, current_rows = entries(before, i, group), entries(after, i, group)
                for row in previous_rows + current_rows:
                    if row in previous_rows and row in current_rows:
                        continue
                    affected = set(row.get("requirements", []))
                    if group == "目标失败时序":
                        for pair in (before, after):
                            for edge in entries(pair, i, "组件关系"):
                                if edge.get("id") == row.get("interface"):
                                    affected.update(edge.get("requirements", []))
                    for req in affected:
                        localized = True
                        for target, relation in requirement_routes.get(req) or {(None, "暂无责任映射")}:
                            flag(target, f"S2 {group}关联 {req}：{relation}")
            if (left == right and not localized) or entries(before, i, "全局设计") != entries(after, i, "全局设计"):
                unknown.add("S2 全局设计或证据变化")
        elif i == 3:
            changed = different(entries(before, i, "工程责任区"), entries(after, i, "工程责任区"), "id")
            for target in changed:
                flag(target, "S3 领域职责或决定变化")
            left, right = entries(before, i, "公共责任"), entries(after, i, "公共责任")
            for r in left + right:
                if r not in left or r not in right:
                    for target in r.get("participants") or [None]:
                        flag(target, "S3 公共契约或参与者变化")
            logical = different(entries(before, i, "逻辑领域树"), entries(after, i, "逻辑领域树"), "id")
            for domain in logical:
                for target in domain_areas.get(domain) or {None}:
                    flag(target, f"S3 逻辑领域 {domain} 的决定或映射变化")
            linked = False
            for stages in (before, after):
                for area in entries(stages, i, "工程责任区"):
                    if area.get("decision_ref") in paths:
                        flag(area.get("id"), "S3 工程区域引用的决定依据变化")
                        linked = True
                for domain in entries(stages, i, "逻辑领域树"):
                    if domain.get("decision_ref") in paths:
                        for target in domain_areas.get(domain.get("id")) or {None}:
                            flag(target, "S3 逻辑领域引用的决定依据变化")
                        linked = True
            if not changed and not logical and not linked and left == right:
                unknown.add("S3 依据变化，尚无明确责任区")
        elif i == 4:
            for path in paths:
                matched = False
                for record in (
                    r
                    for stages in (before, after)
                    for group in ("区域规格", "待核区域规格")
                    for r in entries(stages, i, group)
                ):
                    if path in record.get("inputs", []):
                        flag(record.get("area"), "S4 区域引用的输入变化")
                        matched = True
                for target in areas:
                    if path.startswith(f"docs/architecture/readiness/areas/{target}/s4") or path.startswith(
                        f"modules/{target}/"
                    ):
                        flag(target, "S4 区域规格或审核依据变化")
                        matched = True
                if not matched:
                    unknown.add("S4 共享或未定位的规格依据变化")
        else:
            unknown.add(f"S{i} 输入变化，须核对适用区域")
    pending = sorted(direct)
    visited = set()
    while pending:
        target = pending.pop()
        if target in visited:
            continue
        visited.add(target)
        for user in dependents.get(target, ()):
            downstream.setdefault(user, set()).add(f"依赖受影响区域 {target}")
            pending.append(user)
    return {
        "direct": {a: sorted(r) for a, r in sorted(direct.items())},
        "dependent": {a: sorted(r) for a, r in sorted(downstream.items())},
        "unknown": sorted(unknown),
        "without_identified_change": sorted(areas - direct.keys() - downstream.keys()),
    }
