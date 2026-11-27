"""Bounded sibling tickets share the approved node and the existing dispatch pointer."""

import json
import os

try:
    from . import dispatch_context, git_assist_lib, ownership, ticket_gate
    from .design_inputs import git, path_name, strings
except ImportError:
    import dispatch_context
    import git_assist_lib
    import ownership
    import ticket_gate
    from design_inputs import git, path_name, strings


DIMENSIONS = ("interfaces", "states", "resources", "behaviors")


def actor():
    return os.getenv("DEVKIT_SESSION_ID") or os.getenv("CODEX_THREAD_ID") or os.getenv("CLAUDE_CODE_SESSION_ID")


def branch(node, ticket):
    return f"change/{node.replace('/', '-')}/{ticket_gate.ident(ticket)}"


def branches(root, node):
    prefix = "change/" + node.replace("/", "-") + "/"
    return git(root, "for-each-ref", "--format=%(refname:short)", f"refs/heads/{prefix}").decode().splitlines()


def bounds(item, allowed):
    data = item.get("lane")
    if not isinstance(data, dict) or set(data) != {"peer", "paths", "writer", "receiver", *DIMENSIONS}:
        raise ValueError("双票需要互指、写者、接回人、路径及接口/状态/资源/行为评估；未知项改为串行")
    for field in ("peer", "writer", "receiver"):
        ticket_gate.ident(data[field])
    paths = [path_name(p) for p in strings(data["paths"], "lane.paths")]
    ownership.check_paths(allowed, paths)
    ownership.check_paths(paths, [item["result"]])
    public = (f"modules/{item['node']}/spec", f"modules/{item['node']}/memory", item["book"].rsplit("/", 1)[0])
    if any(ownership.under(p, q) or ownership.under(q, p) for p in paths for q in public):
        raise ValueError("公共规格、共享进度与工单由区域负责人统一维护")
    for field in DIMENSIONS:
        for value in strings(data[field], field, empty=True):
            if value.strip().casefold() in {"unknown", "?", "未知", "待定"}:
                raise ValueError(f"{field} 未定，改为串行")
    return data


def pair(root, base, plan, item):
    tickets, _ = ticket_gate.records(root, base, plan)
    allowed = ownership.roots(ownership.load(root, base), item["node"])
    lane = bounds(item, allowed)
    other = tickets.get(lane["peer"])
    if not other or other["id"] == item["id"] or other["node"] != item["node"] or other["book"] != item["book"]:
        raise ValueError("双票必须属于同一区域与权威工单")
    peer = bounds(other, allowed)
    if peer["peer"] != item["id"] or peer["receiver"] != lane["receiver"] or peer["writer"] == lane["writer"]:
        raise ValueError("双票须互指、使用不同写者和统一接回人")
    if any(ownership.under(a, b) or ownership.under(b, a) for a in lane["paths"] for b in peer["paths"]):
        raise ValueError("双票文件写域相交，改为串行")
    for field in DIMENSIONS:
        if {x.strip().casefold() for x in lane[field]} & {x.strip().casefold() for x in peer[field]}:
            raise ValueError(f"双票 {field} 冲突，改为串行")
    return lane


def read_pointer(root):
    oid = dispatch_context.current(root)
    if not oid:
        raise ValueError("缺少派发引用，无法确认写者")
    return oid, json.loads(git(root, "cat-file", "blob", oid))


def lease(root, base, node, ticket):
    oid, pointer = read_pointer(root)
    if (pointer["base"], pointer["node"], pointer["ticket"]) != (base, node, ticket):
        raise ValueError("票号、节点或基点与获派工作树不符")
    recovered, brief = dispatch_context.recover(root)
    if recovered != node:
        raise ValueError(brief)
    return oid, pointer


def change_writer(root, action, successor, decision):
    oid, record = read_pointer(root)
    node, brief = dispatch_context.recover(root)
    if node != record["node"] or not record.get("writer"):
        raise ValueError("需要有效的具名派发：" + brief)
    identity = actor()
    if action == "transfer":
        if not record.get("stopped") or identity != record["receiver"] or not decision.strip():
            raise ValueError("接替需要原写者显式停工及登记接回人的移交决定")
        record.update(
            writer=ticket_gate.ident(successor), stopped="", transfer=decision, generation=record["generation"] + 1
        )
    else:
        if not identity or identity != record["writer"] or record.get("stopped"):
            raise ValueError("本会话只读，当前没有这张票的写权")
        if action == "check":
            print(f"当前写者 {identity}，票 {record['ticket']}，代次 {record['generation']}")
            return
        if not decision.strip():
            raise ValueError("请给出本会话确认停止施工的依据")
        # A clean tree alone never transfers authority; stopping preserves uncommitted work.
        record.update(stopped=decision, stopped_head=ownership.commit(root, "HEAD"))
    dispatch_context.save_pointer(root, record, oid)
    print(f"写权已更新，票 {record['ticket']}，写者 {record['writer']}，代次 {record['generation']}")


def receive(root, base, node, item, trees):
    name = branch(node, item["id"])
    wt = trees.get(name)
    if not wt or not wt.is_dir():
        raise ValueError(f"接回需要实际的获派工作树 {name}")
    oid, record = lease(wt, base, node, item["id"])
    tip = ownership.commit(wt, "HEAD")
    if actor() != record["receiver"] or not record.get("stopped") or record["stopped_head"] != tip:
        raise ValueError("接回人、原写者停工记录或实际 tip 不符")
    if git_assist_lib.changed_paths(wt) or ownership.commit(root, name) != tip:
        raise ValueError("工作树含未提交成果或票据引用变化")
    ownership.check_tree(root, base, tip, item["lane"]["paths"])
    return {"branch": name, "tip": tip, "pointer": oid}
