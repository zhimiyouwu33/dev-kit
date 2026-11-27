"""Keep only the selected ticket pointer in this worktree's private Git directory."""

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

try:
    from . import ownership, ticket_gate
    from .design_gate import LAYOUT
    from .design_inputs import content, git
except ImportError:
    import ownership
    import ticket_gate
    from design_gate import LAYOUT
    from design_inputs import content, git


# Git keeps refs/worktree private to each linked worktree and updates them atomically.
REF = "refs/worktree/devkit-dispatch"


def current(root):
    result = subprocess.run(["git", "rev-parse", "--verify", "--quiet", REF], cwd=root, capture_output=True, text=True)
    if result.returncode not in (0, 1):
        raise ValueError(result.stderr.strip())
    return result.stdout.strip()


def remember(root, base, node, ticket, previous, **authority):
    if ownership.commit(root, "HEAD") != base:
        raise ValueError("派发期间工作树基点已变化")
    entry = Path(sys.argv[0])
    if entry.name == "devkit" and entry.is_file():
        authority["program"] = {"entry": str(entry.absolute()), "resolved": str(entry.resolve())}
    save_pointer(root, {"base": base, "node": node, "ticket": ticket, **authority}, previous)


def save_pointer(root, record, previous):
    pointer = json.dumps(record).encode()
    obj = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=root, input=pointer, capture_output=True)
    if obj.returncode:
        raise ValueError(obj.stderr.decode().strip())
    oid = obj.stdout.decode().strip()
    result = subprocess.run(
        ["git", "update-ref", REF, oid, previous or "0" * len(oid)], cwd=root, capture_output=True, text=True
    )
    if result.returncode:
        raise ValueError(f"工作树派发引用更新失败，请重新核对本次派发：{result.stderr.strip()}")


def check_checkout(root, item):
    for _, name, expected in item["required_results"].values():
        path = root / name
        if path.resolve() == root.resolve() / name and path.is_file():
            # Clean filters, including autocrlf, use this exact tracked path's Git attributes.
            actual = git(root, "hash-object", "--path=" + name, "--", name).decode().strip()
            if actual == expected:
                continue
        raise ValueError(f"实际工作树缺少固定前置成果或内容不符：{name} {expected}")


def describe(base, item, allowed, tests):
    node = item["node"]
    book = item["book"]
    folder = book.rsplit("/", 1)[0]
    return "\n".join(
        [
            f"本次派发票：{item['id']}（父票 {item['parent']}，节点 {node}）",
            f"固定基点：{base}",
            f"权威工单：git show {base}:{book}",
            f"确认与验收规格：同一基点的 {folder}/proposal.md、{folder}/delta.md",
            "写域：" + "、".join(allowed or [f"modules/{node}"]),
            f"成果：{item['result']}；前置：" + ("、".join(item["needs"]) or "无"),
            *(
                f"前置成果 {key}：{path} @ {oid}（工单 {book}）"
                for key, (book, path, oid) in item["required_results"].items()
            ),
            "区域验收：" + "、".join(tests),
            f"父票共同验收：{item['journey']}",
        ]
    )


def missing_pointer(root):
    branch = subprocess.run(["git", "symbolic-ref", "-q", "--short", "HEAD"], cwd=root, capture_output=True, text=True)
    if not branch.stdout.startswith(("feat/", "change/")) or not (root / LAYOUT).is_file():
        return ""
    plan = tomllib.loads(content(root, "HEAD", LAYOUT))
    if plan.get("ticket_books"):
        tickets, _ = ticket_gate.records(root, "HEAD", plan)
        if any(
            branch.stdout.strip()
            in ("feat/" + t["node"].replace("/", "-"), f"change/{t['node'].replace('/', '-')}/{t['id']}")
            for t in tickets.values()
        ):
            return "本工作树缺少派发引用，请停止施工，由派发方核对原工单，用 --ticket 和 --reuse 重新派发。"
    return ""


def recover(root):
    if not (root / ".git").exists():
        return None, ""
    try:
        oid = current(root)
        if not oid:
            return None, missing_pointer(root)
        pointer = json.loads(git(root, "cat-file", "blob", oid))
        base, node, ticket = (pointer[k] for k in ("base", "node", "ticket"))
        if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", base):
            raise ValueError("固定提交身份无效")
        branch = git(root, "symbolic-ref", "--short", "HEAD").decode().strip()
        expected = "feat/" + node.replace("/", "-")
        if pointer.get("side"):
            expected = f"change/{node.replace('/', '-')}/{ticket_gate.ident(ticket)}"
        if branch != expected or ownership.feature_base(root, base, "HEAD") != base:
            raise ValueError("分支或基点与派发记录不符")
        plan = tomllib.loads(content(root, base, LAYOUT))
        item = ticket_gate.start(root, base, plan, node, ticket)
        check_checkout(root, item)
        head = ownership.commit(root, "HEAD")
        paths = [*item["authority_paths"], item["journey"], ownership.CONFIG, LAYOUT]
        for diff in (["diff", "--quiet", base, head], ["diff", "--quiet", base]):
            if subprocess.run(["git", "--literal-pathspecs", *diff, "--", *paths], cwd=root).returncode:
                raise ValueError("工单、前置依据、旅程或派发边界已变化，请重新派发")
        mapping = ownership.load(root, base)
        allowed = ownership.roots(mapping, node)
        tests = ownership.test_scopes(root, base, mapping, node) if mapping is not None else allowed
        status = ""
        if pointer.get("side"):
            allowed = item["lane"]["paths"]
        if pointer.get("writer"):
            status = f"\n登记写者 {pointer['writer']}，接回人 {pointer['receiver']}，授权代次 {pointer['generation']}。"
            status += "原写者已明确停工。" if pointer.get("stopped") else "外部会话是否运行未知。"
            status += "新会话默认只读，施工前用 devkit spawn --check-writer 核实。"
        else:
            status = "\n旧票未登记会话身份，外部写者状态未知。新会话只读，接替须总包核实原写者停工及显式移交。"
        if program := pointer.get("program"):
            status += f"\n固定 CLI 入口：{program['entry']}"
        return node, describe(base, item, allowed, tests) + f"\n工作树当前提交：{head}" + status
    except (KeyError, TypeError, AttributeError, ValueError, OSError) as exc:
        return None, f"派发记录无法确认，请停止施工并核对派发：{exc}"
