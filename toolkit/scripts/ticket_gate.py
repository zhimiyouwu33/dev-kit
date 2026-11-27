"""Read the sole tasks.md record at a fixed Git object; never provision a tracker."""

import re
import tomllib

try:
    from . import ownership
    from .design_inputs import content, inventory, meaningful, path_name, strings
except ImportError:
    import ownership
    from design_inputs import content, inventory, meaningful, path_name, strings


def books(root, revision, plan):
    locations = strings(plan.get("ticket_books", []), "ticket_books", empty=True)
    files = inventory(root, revision) if locations else {}
    found = {}
    for raw in locations:
        where = path_name(raw)
        if where.endswith("/tasks.md"):
            paths = [where]
        elif where.endswith("/changes") and any(p.startswith(where + "/") for p in files):
            paths = [
                p
                for p in files
                if p.startswith(where + "/")
                and p.endswith("/tasks.md")
                and len(p[len(where) + 1 :].split("/")) == 2
                and p[len(where) + 1 :].split("/")[0] not in {"_template", "archive"}
                and "devkit-tickets" in content(root, revision, p)
            ]
        else:
            raise ValueError("票据应登记既有 tasks.md 或区域 changes 目录")
        for p in paths:
            if p in found or files.get(p, ("",))[0] not in {"100644", "100755"}:
                raise ValueError(f"票据重复或不是普通文件：{p}")
            folder = p.rsplit("/", 1)[0]
            found[p] = tuple(files.get(f"{folder}/{name}") for name in ("tasks.md", "proposal.md", "delta.md"))
    return found


def records(root, revision, plan):
    paths = books(root, revision, plan)
    tickets, parents = {}, {}
    files = inventory(root, revision) if paths else {}
    for path in paths:
        if not path_name(path).endswith("/tasks.md") or files.get(path, ("",))[0] not in {"100644", "100755"}:
            raise ValueError(f"票据必须使用固定的 tasks.md：{path}")
        blocks = re.findall(r"^```devkit-tickets\n(.*?)^```[ \t]*$", content(root, revision, path), re.M | re.S)
        if len(blocks) != 1:
            raise ValueError(f"需要唯一 devkit-tickets 票据正文：{path}")
        data = tomllib.loads(blocks[0])
        if (
            set(data) != {"parent", "journey", "tickets"}
            or not isinstance(data["tickets"], list)
            or not data["tickets"]
        ):
            raise ValueError("父票需绑定共同旅程及必要子项")
        parent = ident(data["parent"])
        if parent in parents:
            raise ValueError(f"父票重复：{parent}")
        journey = path_name(data["journey"])
        if files.get(journey, ("",))[0] not in {"100644", "100755"}:
            raise ValueError("父旅程须是可达的已批准测试文件")
        approved = [plan["scope"], *plan.get("boundary_tests", []), *plan.get("candidate_tests", [])]
        if not any(ownership.under(journey, x) for x in approved):
            raise ValueError("父旅程不属于获准的共同验收")
        parents[parent] = (journey, [])
        for item in data["tickets"]:
            if not isinstance(item, dict) or set(item) - {"lane"} != {"id", "node", "state", "result", "blob", "needs"}:
                raise ValueError("票据字段不完整或有未知字段")
            key = ident(item["id"])
            if key in tickets or item["state"] not in {"draft", "ready", "done", "blocked"}:
                raise ValueError(f"票号重复或状态未知：{key}")
            result = path_name(item["result"])
            node = path_name(item["node"])
            allowed = ownership.roots(ownership.load(root, revision), node)
            if not any(ownership.under(result, p) for p in allowed) and not result.startswith("contracts/"):
                raise ValueError("票据成果不属于负责区域的写域或公共契约")
            if item["blob"] and not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", item["blob"]):
                raise ValueError("成果身份需要 Git blob 全号")
            strings(item["needs"], "needs", empty=True)
            tickets[key] = {**item, "book": path}
            parents[parent][1].append(key)
    return tickets, parents


def ident(value):
    if not isinstance(value, str) or not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]*", value):
        raise ValueError("票号或父需求号无效")
    return value


def evidence(files, t):
    path = t["result"]
    if not t["blob"] or files.get(path, ("", None)) not in {("100644", t["blob"]), ("100755", t["blob"])}:
        raise ValueError(f"固定基点读不到必要成果 {t['id']}:{path}")


def confirmed(root, rev, t):
    folder = t["book"].rsplit("/", 1)[0]
    files = inventory(root, rev)
    proposal, delta, task = (folder + "/" + n for n in ("proposal.md", "delta.md", "tasks.md"))
    if any(files.get(p, ("",))[0] not in {"100644", "100755"} for p in (proposal, delta, task)):
        raise ValueError("提案、增量或工单并非同一固定提交的普通文件")
    body = content(root, rev, proposal)
    meaningful(content(root, rev, delta), delta)
    required = {"状态": "已确认", "已核规格": files[delta][1], "已核票据": files[task][1]}
    if any(re.findall(rf"^- {k}：[ \t]*(.*)$", body, re.M) != [v] for k, v in required.items()) or not re.search(
        r"^- 确认：[ \t]*\S", body, re.M
    ):
        raise ValueError(f"提案未确认或在确认后修改了规格、票据：{proposal}")


def prerequisites(tickets, key, files, chain=(), *, check=None):
    if key in chain:
        raise ValueError("循环依赖：" + " → ".join((*chain, key)))
    if key not in tickets:
        raise ValueError("未知阻塞票：" + key)
    if check:
        check(tickets[key])
    for edge in tickets[key]["needs"]:
        dep, _, kind = edge.partition(":")
        if kind not in {"contract", "result"} or dep not in tickets:
            raise ValueError("未知依赖或类型：" + edge)
        prerequisites(tickets, dep, files, (*chain, key), check=check)
        prior = tickets[dep]
        if kind == "contract" and not prior["result"].startswith("contracts/"):
            raise ValueError("契约前置必须指向已批准公共契约")
        if kind == "result" and (prior["state"] != "done" or prior["result"].startswith("contracts/")):
            raise ValueError(f"实现前置尚未完成：{dep}")
        evidence(files, prior)


def start(root, revision, plan, node, ticket):
    if plan.get("ticket_books"):
        authority = ownership.feature_base(root, "main", revision)
        if books(root, authority, plan) != books(root, revision, plan):
            raise ValueError("施工工作区不能改写原始工单再自行授权")
    tickets, parents = records(root, revision, plan)
    owned = {k for k, t in tickets.items() if t["node"] == node}
    if not owned and not ticket:
        return
    if ticket not in owned or tickets[ticket]["state"] != "ready":
        raise ValueError("请选择属于本节点且 ready 的票据 --ticket")
    authority_paths = set()
    required_results = {}

    def check(item):
        if item["id"] != ticket:
            required_results[item["id"]] = (item["book"], item["result"], item["blob"])
        confirmed(root, revision, item)
        folder = item["book"].rsplit("/", 1)[0]
        authority_paths.update(f"{folder}/{part}.md" for part in ("proposal", "delta", "tasks"))

    prerequisites(tickets, ticket, inventory(root, revision), check=check)

    parent, journey = next((p, j) for p, (j, children) in parents.items() if ticket in children)
    return {
        **tickets[ticket],
        "parent": parent,
        "journey": journey,
        "authority_paths": sorted(authority_paths),
        "required_results": required_results,
    }


def candidate(root, base, revision, plan, selected, close):
    if not plan.get("ticket_books") and not close:
        return {}
    now = inventory(root, revision)
    if books(root, base, plan) != books(root, revision, plan):
        raise ValueError("候选不能改写派发基点上的父票或完成依据")
    tickets, parents = records(root, base, plan)
    if not close:
        return {}
    if close not in parents:
        raise ValueError("未知父需求：" + close)
    journey, children = parents[close]
    for key in children:
        t = tickets[key]
        if t["state"] in {"draft", "blocked"} or t["node"] not in selected:
            raise ValueError(f"父票未纳入必要子项：{key}")
        prerequisites(tickets, key, now, check=lambda t: confirmed(root, base, t))
        evidence(inventory(root, selected[t["node"]]), t)
        evidence(now, t)
    return {"parent": close, "journey": journey, "children": children}
