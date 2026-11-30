"""Validate the bounded material and ownership recorded at each design stage."""

import re

try:
    from .design_inputs import git, path_name
    from .readiness_structure import capability_tree, component_links, domain_links, field, labels, rows
except ImportError:
    from design_inputs import git, path_name
    from readiness_structure import capability_tree, component_links, domain_links, field, labels, rows


def regular(files, path):
    path = path_name(path)
    if files.get(path, (None,))[0] not in ("100644", "100755"):
        raise ValueError(f"固定提交缺少普通文件 {path}")
    return files[path][1]


def area_name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*(?:/[a-z0-9][a-z0-9-]*)*", value):
        raise ValueError("需要完整的小写区域标识")
    return value


def sources(root, data, files, ctx, pins):
    members, objects = {}, {}
    for item in rows(data, "sources"):
        ident = field(item, "id")
        if ident in members or ("intake" in item) == ("path" in item):
            raise ValueError("来源 id 须唯一，且须指定 path 或 intake 之一")
        if "path" in item:
            path = path_name(item["path"])
            oid = regular(files, path)
            pins[path] = oid
            objects[ident] = {path: oid}
            members[ident] = {path: int(git(root, "cat-file", "-s", oid))}
        else:
            try:
                from . import intake_context, intake_records, intake_store
            except ImportError:
                import intake_context
                import intake_records
                import intake_store
            context = intake_context.worktree_context(root)
            row = intake_records.source_record(context, item["intake"])
            intake_store.verify(context, item["intake"])
            pins["intake:" + ident] = intake_records.fingerprint(row["members"])
            objects[ident] = {m["path"]: m["sha256"] for m in row["members"] if m["kind"] == "file"}
            members[ident] = {m["path"]: m["size"] for m in row["members"] if m["kind"] == "file"}
        if not members[ident]:
            raise ValueError(f"来源没有可核对文件 {ident}")
    ctx["members"] = members
    ctx["source_objects"] = objects
    ctx["receipts"] = {s["id"]: s["intake"] for s in data["sources"] if "intake" in s}
    ctx["source_authorities"] = {s["id"]: s.get("authority") for s in data["sources"]}


def coverage(data, ctx):
    requirements = set(labels(data, "requirements", empty="ledger" in data))
    expected = {(s, p): n for s, parts in ctx["members"].items() for p, n in parts.items()}
    mapped, seen = set(), set()
    for item in rows(data, "coverage"):
        member = item.get("member")
        if not isinstance(member, str):
            raise ValueError("coverage.member 须原样填写来源清单中的成员名")
        # A private standalone file has the empty member name. Match against the
        # verified source inventory, so this does not alias a Git path or archive entry.
        key = (field(item, "source"), member)
        if key not in expected or key in seen:
            raise ValueError(f"未知或重复的成员覆盖 {key}")
        seen.add(key)
        field(item, "finding")
        ranges = item.get("ranges")
        if not isinstance(ranges, list):
            raise ValueError("ranges 须列出实际已读字节区间")
        last = total = 0
        for span in ranges:
            if not isinstance(span, list) or len(span) != 2 or any(type(i) is not int for i in span):
                raise ValueError("每个已读区间为 [start,end)")
            start, end = span
            if not last <= start < end <= expected[key]:
                raise ValueError("已读区间无效、重叠或越过文件末尾")
            total += end - start
            last = end
        refs = set(labels(item, "requirements", empty=True))
        if not refs <= requirements or (refs and not total):
            raise ValueError("来源须已读且需求引用有效")
        mapped |= refs
        if total < expected[key]:
            field(item, "reason")
            if item.get("effect") != "defer":
                raise ValueError(f"{key} 尚有影响当前阶段的未读范围")
    if set(expected) != seen or mapped != requirements:
        raise ValueError("来源成员或项目需求尚未完整覆盖")
    ctx["requirements"] = requirements


def questions(data, ctx):
    issues = rows(data, "questions", optional=True)
    for issue in issues:
        for name in ("question", "owner", "scope"):
            field(issue, name)
        if issue["scope"] != "global":
            area_name(issue["scope"])
        if type(issue.get("blocking")) is not bool:
            raise ValueError("问题需明确 blocking")
        if issue["blocking"] and issue["scope"] == "global":
            raise ValueError("存在影响全局的待决问题：" + issue["question"])
    ctx["questions"] = issues


def areas(data, ctx):
    names, owned, supported = set(), set(), set()
    if "areas" not in data:
        raise ValueError("列出选定责任区；只有公共事项时明确填写 areas=[]")
    for item in rows(data, "areas", optional=True):
        area = area_name(item.get("id"))
        refs = set(labels(item, "requirements", empty=True))
        if area in names or owned & refs:
            raise ValueError("区域重复或需求有多个主责区域")
        for key in ("ownership", "contract"):
            field(item, key)
        if item.get("maturity") not in {"detailed", "outline"}:
            raise ValueError("maturity 须区分 detailed / outline")
        names.add(area)
        if refs:
            supported.add(area)
        owned |= refs
    for shared in rows(data, "shared", optional=True):
        field(shared, "owner")
        field(shared, "contract")
        refs = set(labels(shared, "requirements"))
        if owned & refs:
            raise ValueError("区域或公共主责重复认领需求")
        if "participants" in shared:
            supported.update(labels(shared, "participants", empty=True))
        owned |= refs
    if owned != ctx["requirements"]:
        raise ValueError("每个需求须由一个选定区域或一项公共责任认领")
    if any(q["scope"] != "global" and q["scope"] not in names for q in ctx["questions"]):
        raise ValueError("未决问题引用了未列入领域图的区域")
    if "ledger_items" in ctx and names - supported:
        raise ValueError(
            "台账项目的每个区域须主责入选需求或参与有入选需求的共享契约：" + "、".join(sorted(names - supported))
        )
    ctx["areas"] = sorted(names)


def validate(root, stage, data, files, ctx, area):
    field(data, "author")
    pins = {p: regular(files, p) for p in labels(data, "inputs")}
    if stage == 0:
        sources(root, data, files, ctx, pins)
        if "missing" in data:
            labels(data, "missing", empty=True)
    elif stage == 1:
        coverage(data, ctx)
        capability_tree(data, ctx)
        if "ledger" in data:
            try:
                from . import requirements_ledger
            except ImportError:
                import requirements_ledger
            path = path_name(data["ledger"])
            pins[path] = regular(files, path)
            ctx["ledger_items"] = requirements_ledger.read(root, pins[path], data, ctx)
        if "assessment" in data:
            try:
                from . import requirement_assessment
            except ImportError:
                import requirement_assessment
            requirement_assessment.attach(root, data, files, ctx)
    elif stage == 2:
        for name in ("goal", "boundaries", "journey", "failure"):
            field(data, name)
        questions(data, ctx)
        component_links(data)
    elif stage == 3:
        areas(data, ctx)
        domain_links(data, ctx)
    else:
        if data.get("area") != area:
            raise ValueError("区域记录与正在审核的区域身份不同")
        for name in ("scope", "contract", "acceptance", "failure"):
            field(data, name)
        open_issues = {q["question"] for q in ctx["questions"] if q["scope"] == area and q["blocking"]}
        resolutions = rows(data, "resolutions", optional=True)
        if {field(r, "question") for r in resolutions} != open_issues:
            raise ValueError("须登记本区每个阻断问题的实际裁决")
        for item in resolutions:
            field(item, "decision")
    if "assessment" in ctx:
        try:
            from . import design_chain
        except ImportError:
            import design_chain
        design_chain.validate(stage, data, files, ctx, area)
    return pins
