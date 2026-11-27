"""Bounded sibling tickets share the approved node and the existing dispatch pointer."""

import hashlib
import json
import os

try:
    from . import brownfield_gate, dispatch_context, git_assist_lib, ownership, ticket_gate
    from .design_inputs import git, path_name, strings
except ImportError:
    import brownfield_gate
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
            if value.strip().casefold() in {"unknown", "not_assessed", "?", "*", "未知", "待确认", "待定"}:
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
    used = {key.strip().casefold() for field in DIMENSIONS for key in lane[field]}
    shared = used.intersection(key.strip().casefold() for field in DIMENSIONS for key in peer[field])
    if shared:
        raise ValueError("双票影响同一接口、状态、资源或行为，改为串行：" + "、".join(sorted(shared)))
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


def stopped_changes(root):
    """Confirm the same index, tracked edits and untracked files at transfer time."""
    h = hashlib.sha256()
    for flags in (["--cached"], []):
        h.update(git(root, "diff", "--no-ext-diff", "--binary", *flags))
    for raw in git(root, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0"):
        if not raw:
            continue
        p = root / os.fsdecode(raw)
        if p.is_symlink():
            raise ValueError("移交前请核实未跟踪的符号链接")
        h.update(raw + b"\0")
        with p.open("rb") as stream:
            h.update(hashlib.file_digest(stream, "sha256").digest())
    return h.hexdigest()


def change_writer(root, action, successor, decision, receiver=None):
    oid, record = read_pointer(root)
    node, brief = dispatch_context.recover(root)
    if node != record["node"]:
        raise ValueError("需要有效的原始派发：" + brief)
    identity = actor()
    if not record.get("writer"):
        if action != "stop" or not identity or not receiver or identity == receiver or not decision.strip():
            raise ValueError("旧票缺少写者身份；由原写者 --stop-writer --receiver 指定独立接回人并记录停工依据")
        record.update(writer=ticket_gate.ident(identity), receiver=ticket_gate.ident(receiver), generation=1)
    elif receiver and receiver != record["receiver"]:
        raise ValueError("不能借停工改变已登记接回人")
    if action == "transfer":
        if not record.get("stopped") or identity != record["receiver"] or not decision.strip():
            raise ValueError("接替需要原写者显式停工及登记接回人的移交决定")
        if record["stopped_head"] != ownership.commit(root, "HEAD") or record["changes"] != stopped_changes(root):
            raise ValueError("原写者确认后工作树已变化，请重新核对现场")
        if successor == record["writer"]:
            raise ValueError("接替会话须不同于原写者")
        if record.get("side"):
            for name in branches(root, node):
                wt = git_assist_lib.worktrees(root).get(name)
                if wt is None:
                    raise ValueError("无法核实同区写者")
                if wt != root and read_pointer(wt)[1].get("writer") == successor:
                    raise ValueError("两张票需保持独立写者")
        record.update(
            writer=ticket_gate.ident(successor), stopped="", transfer=decision, generation=record["generation"] + 1
        )
    else:
        if not identity or identity != record["writer"] or (record.get("stopped") and action != "stop"):
            raise ValueError("本会话只读，当前没有这张票的写权")
        if action == "check":
            print(f"当前写者 {identity}，票 {record['ticket']}，代次 {record['generation']}")
            return
        if not decision.strip():
            raise ValueError("请给出本会话确认停止施工的依据")
        # A clean tree alone never transfers authority; stopping preserves uncommitted work.
        record.update(stopped=decision, stopped_head=ownership.commit(root, "HEAD"), changes=stopped_changes(root))
    dispatch_context.save_pointer(root, record, oid)
    print(f"写权已更新，票 {record['ticket']}，写者 {record['writer']}，代次 {record['generation']}")


def receive(root, base, node, item, trees, *, side=True):
    name = branch(node, item["id"]) if side else git_assist_lib.feat_branch(node)
    wt = trees.get(name)
    if not wt or not wt.is_dir():
        raise ValueError(f"接回需要实际的获派工作树 {name}")
    oid, record = lease(wt, base, node, item["id"])
    tip = ownership.commit(wt, "HEAD")
    if actor() != record["receiver"] or not record.get("stopped") or record["stopped_head"] != tip:
        raise ValueError("接回人、原写者停工记录或实际 tip 不符")
    if git_assist_lib.changed_paths(wt) or ownership.commit(root, name) != tip:
        raise ValueError("工作树含未提交成果或票据引用变化")
    allowed = item["lane"]["paths"] if side else ownership.roots(ownership.load(root, base), node)
    ownership.check_tree(root, base, tip, allowed)
    return {"branch": name, "tip": tip, "pointer": oid}


def accepted(root, base, node, tip, branch, pointer=None):
    records = brownfield_gate.store(root) / "candidates"
    for sha in git(root, "rev-list", "--first-parent", base).decode().splitlines():
        path = records / (sha + ".json")
        if not path.is_file():
            continue
        row = json.loads(path.read_text())
        if row.get("revision") != sha or row.get("passed") is not True:
            continue
        selected = row.get("selected", {}).get(node)
        lane = row.get("lanes", {}).get(branch, {})
        if (
            branch.startswith("change/")
            or lane
            or (pointer and json.loads(git(root, "cat-file", "blob", pointer)).get("writer"))
        ):
            ticket = branch.rsplit("/", 1)[-1] if branch.startswith("change/") else lane.get("ticket")
            if (lane.get("branch"), lane.get("node"), lane.get("ticket"), lane.get("tip")) != (
                branch,
                node,
                ticket,
                tip,
            ):
                continue
            if not pointer or lane.get("pointer") != pointer:
                continue
            record = json.loads(git(root, "cat-file", "blob", pointer))
            if record.get("node") != node or record.get("ticket") != ticket or not selected:
                continue
            if not git_assist_lib.is_ancestor(tip, selected, root) or not git_assist_lib.is_ancestor(
                selected, sha, root
            ):
                continue
            return True
        if pointer:
            dispatch = json.loads(git(root, "cat-file", "blob", pointer))
            if dispatch.get("base") == tip or dispatch.get("node") != node:
                continue
        if selected == tip and git_assist_lib.is_ancestor(tip, sha, root):
            return True
    return False
