"""Prepare one regional tip from the two independently authorized ticket tips."""

from devkit.core.brownfield import git, pin
from devkit.core.update_regions import proves_infrastructure
from devkit.runtime import design_gate, ownership, ticket_gate, ticket_lanes
from devkit.runtime.git_assist_lib import is_ancestor, worktrees


def receive(root, base, node, item, trees, *, side):
    name = ticket_lanes.branch(node, item["id"]) if side else "feat/" + node.replace("/", "-")
    if name not in trees:
        raise ValueError(f"找不到施工工作树 {name}")
    _, pointer = ticket_lanes.read_pointer(trees[name])
    original = pointer["base"]
    if original != base:
        if not proves_infrastructure(root, original, base):
            raise ValueError("派发后的公共提交缺少连续的基础设施回执")
        old_plan = design_gate.require_ready(root, original)
        old = ticket_gate.start(root, original, old_plan, node, item["id"])
        if old != item or git(
            root,
            "diff",
            "--name-only",
            original,
            base,
            "--",
            "docs/architecture",
            "docs/engineering.md",
            ownership.CONFIG,
            "contracts",
            f"modules/{node}/spec",
            item["journey"],
            *item["authority_paths"],
        ):
            raise ValueError("旧票的工单、依赖、规格或公共契约已变化，需要定向复核")
    return {**ticket_lanes.receive(root, original, node, item, trees, side=side), "dispatch_base": original}


def include_baseline(root, base, tip, original):
    if original == base:
        return tip
    tree = git(root, "merge-tree", "--write-tree", base, tip)
    return git(
        root, "commit-tree", tree, "-p", base, "-p", tip, "-m", "merge: verify old ticket on updated infrastructure"
    )


def selections(root, base, requested, close):
    groups = {}
    for option in requested:
        node, sep, ref = option.partition("=")
        if not sep or not node or not ref:
            raise ValueError("按 节点=提交 指定各项")
        groups.setdefault(node, []).append(ref)
    records = {}
    children = ()
    plan = {}
    if (root / design_gate.LAYOUT).exists():
        plan = design_gate.require_ready(root, base)
        records, parents = ticket_gate.records(root, base, plan)
        children = parents.get(close, (None, ()))[1]
    result, receipts = {}, {}
    trees = worktrees(root)
    for node, refs in groups.items():
        needed = [t for t in records.values() if t["node"] == node and t.get("lane") and t["state"] != "draft"]
        names = {ticket_lanes.branch(node, t["id"]): t for t in needed}
        live = set(ticket_lanes.branches(root, node))
        is_closing = any(t["id"] in children for t in needed)
        if not (live or is_closing or set(refs).intersection(names)):
            if len(refs) != 1:
                raise ValueError("一个节点只能选择一次，双票须从其已派发支线接回")
            result[node] = pin(root, refs[0])
            normal = "feat/" + node.replace("/", "-")
            if normal in trees and ticket_lanes.dispatch_context.current(trees[normal]):
                _, pointer = ticket_lanes.read_pointer(trees[normal])
                if not pointer.get("writer") and not is_ancestor(base, result[node], root):
                    raise ValueError("旧票须由原写者 --stop-writer --receiver 指定接回人，再从当前基点接回")
                if pointer.get("writer"):
                    item = ticket_gate.start(root, base, plan, node, pointer["ticket"])
                    receipt = receive(root, base, node, item, trees, side=False)
                    if receipt["tip"] != result[node]:
                        raise ValueError("具名票实际 tip 不一致")
                    result[node] = include_baseline(root, base, receipt["tip"], receipt["dispatch_base"])
                    receipts[normal] = {"node": node, "ticket": item["id"], **receipt}
            continue
        if len(refs) != 2 or len(set(refs)) != 2 or live != set(refs) or live - names.keys():
            raise ValueError("同区双票须一起选择两个已派发支线并复核写权")
        first, second = (names[r] for r in refs)
        scoped = ticket_gate.start(root, base, plan, node, first["id"])
        if close != scoped["parent"]:
            raise ValueError("同区双票须通过 --close 运行其已批准父旅程")
        lane = ticket_lanes.pair(root, base, plan, scoped)
        if lane["peer"] != second["id"]:
            raise ValueError("所选双票与批准的配对不符")
        tips = []
        for ref in refs:
            item = ticket_gate.start(root, base, plan, node, names[ref]["id"])
            receipt = receive(root, base, node, item, trees, side=True)
            receipts[ref] = {"node": node, "ticket": item["id"], **receipt}
            tips.append(receipt["tip"])
        tree = git(root, "merge-tree", "--write-tree", *tips)
        combined = git(
            root, "commit-tree", tree, "-p", tips[0], "-p", tips[1], "-m", f"merge({node}): receive bounded tickets"
        )
        originals = {receipts[ref]["dispatch_base"] for ref in refs}
        if len(originals) != 1:
            raise ValueError("双票未共享同一派发基点")
        combined = include_baseline(root, base, combined, originals.pop())
        ownership.check_tree(root, base, combined, [*lane["paths"], *second["lane"]["paths"]])
        result[node] = combined
    return result, receipts


def recheck(root, base, receipts):
    if not receipts:
        return
    plan = design_gate.require_ready(root, base)
    trees = worktrees(root)
    for ref, record in receipts.items():
        item = ticket_gate.start(root, base, plan, record["node"], record["ticket"])
        fresh = receive(root, base, record["node"], item, trees, side=ref.startswith("change/"))
        if any(fresh[k] != record.get(k, base if k == "dispatch_base" else None) for k in fresh):
            raise ValueError(f"双票接回依据变化，需重验：{ref}")
