"""Validate reference lists and explicit logical relationships in stage records."""

try:
    from .design_inputs import strings
except ImportError:
    from design_inputs import strings


def field(data, key):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"缺少有效的 {key}")
    return value.strip()


def rows(data, key, *, optional=False):
    value = data.get(key, []) if optional else data.get(key)
    if not isinstance(value, list) or (not value and not optional) or not all(isinstance(x, dict) for x in value):
        raise ValueError(f"{key} 须为记录列表")
    return value


def labels(data, key, *, empty=False):
    values = strings(data.get(key), key, empty=empty)
    if len(set(values)) != len(values) or any(v != v.strip() for v in values):
        raise ValueError(f"{key} 有重复或空白标识")
    return values


def hierarchy(items, ids):
    """Explicit parent relations must form a forest, independent of filesystem paths."""
    parents = {field(item, "id"): field(item, "parent") for item in items if "parent" in item}
    if not set(parents.values()) <= ids:
        raise ValueError("parent 引用了未登记的上级")
    for node in parents:
        seen = set()
        while node in parents:
            if node in seen:
                raise ValueError("parent 包含循环")
            seen.add(node)
            node = parents[node]


def capability_tree(data, ctx):
    if "capabilities" not in data:
        return
    items = rows(data, "capabilities", optional="assessment" in data)
    ids, covered = set(), set()
    for item in items:
        ident = field(item, "id")
        if ident in ids:
            raise ValueError("能力标识重复")
        ids.add(ident)
        field(item, "title")
        covered.update(labels(item, "requirements", empty=True))
    hierarchy(items, ids)
    if not covered <= ctx["requirements"] or ("assessment" not in data and covered != ctx["requirements"]):
        raise ValueError("能力树须覆盖本阶段全部需求且不可引用未知需求")


def scope_links(data, items, ids):
    hierarchy(items, ids)
    for item in items:
        if "depends_on" in item:
            deps = set(labels(item, "depends_on", empty=True))
            if not deps <= ids or item["id"] in deps:
                raise ValueError("依赖引用未知项或自身")
        for key in ("reason", "alternative", "reconsider_if"):
            if key in item:
                field(item, key)
        if "decision_ref" in item and field(item, "decision_ref") not in data["inputs"]:
            raise ValueError("决定依据须引用本阶段 inputs 中的实际文件")


def domain_links(data, ctx):
    area_ids = set(ctx["areas"])
    scope_links(data, data["areas"], area_ids)
    if "domains" not in data:
        return
    domains = rows(data, "domains", optional=True)
    ids = {field(d, "id") for d in domains}
    shared = [field(r, "id") for r in rows(data, "shared", optional=True) if "id" in r]
    if len(domains) != len(ids) or len(shared) != len(set(shared)):
        raise ValueError("逻辑领域、公共责任各自须有唯一标识")
    scope_links(data, domains, ids)
    for domain in domains:
        field(domain, "title")
        if not set(labels(domain, "areas", empty=True)) <= area_ids:
            raise ValueError("逻辑领域引用未知工程责任区")
        for key, valid in (("shared", set(shared)), ("requirements", ctx["requirements"])):
            if key in domain and not set(labels(domain, key, empty=True)) <= valid:
                raise ValueError(f"逻辑领域引用了未知的 {key}")


def component_links(data):
    if "components" not in data and "relationships" not in data:
        return
    components = set(labels(data, "components"))
    for edge in rows(data, "relationships", optional=True):
        if not {field(edge, "source"), field(edge, "target")} <= components:
            raise ValueError("全局关系须引用已登记的组件")
        field(edge, "contract")
