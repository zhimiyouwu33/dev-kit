"""Resolve the intake inbox and the existing authorization of a real Git worktree."""

import hashlib
import os
import re
import stat
import subprocess
import tomllib
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

try:
    from . import dispatch_context, ownership, ticket_gate, ticket_lanes
    from .design_inputs import content, path_name
except ImportError:
    import dispatch_context
    import ownership
    import ticket_gate
    import ticket_lanes
    from design_inputs import content, path_name

LAYOUT = dispatch_context.LAYOUT
NODE = re.compile(r"[a-z0-9][a-z0-9_-]*(/[a-z0-9][a-z0-9_-]*)*")


def git(root, *args, required=True):
    flags = [] if args[0] == "check-ignore" else ["--literal-pathspecs"]
    run = subprocess.run(["git", "--no-optional-locks", *flags, *args], cwd=root, capture_output=True)
    if run.returncode and required:
        raise ValueError(f"不能核实收件范围：git {args[0]}")
    return run


def absolute(path, cwd=None):
    """Reject symlinks even when their target would remain in the same scope."""
    path = Path(path)
    path = (cwd or Path.cwd()) / path if not path.is_absolute() else path
    if ".." in path.parts:
        raise ValueError("收件路径不能含 ..")
    for part in (*reversed(path.parents), path):
        if part.is_symlink():
            raise ValueError("收件路径不能经过符号链接")
    return path


def private(path):
    if not path.exists():
        return
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise ValueError("私有收件目录需要由本机当前用户独占")


def registered_nodes(root, base):
    entries = git(root, "ls-tree", "-r", "--name-only", "-z", base, "--", "modules").stdout
    prefix, suffix = "modules/", "/spec/SPEC.md"
    return {
        node
        for name in os.fsdecode(entries).split("\0")
        if name.startswith(prefix)
        and name.endswith(suffix)
        and NODE.fullmatch(node := name[len(prefix) : -len(suffix)])
    }


def node_at(start, root, nodes):
    for path in (start, *start.parents):
        if path == root:
            break
        rel = path.relative_to(root).as_posix()
        if rel.startswith("modules/") and rel[8:] in nodes:
            return rel[8:]
    return ""


@dataclass(frozen=True)
class Context:
    start: Path
    root: Path
    common: Path
    identity: tuple
    base: str
    state_root: Path
    store: Path
    default_inbox: Path
    inbox: Path
    node: str
    pointer: str
    actor: str | None
    allowed: tuple
    problem: str
    worktrees: tuple

    def authority(self, owner):
        if self.problem:
            raise ValueError(self.problem)
        if owner is not None and owner != self.actor:
            raise ValueError("显式负责人和本会话身份不一致")
        return (
            self.root,
            self.identity,
            self.base,
            self.node,
            self.inbox,
            self.store,
            self.pointer,
            self.actor,
            self.allowed,
        )


def worktree_entries(root):
    result = []
    path = None
    branch = None
    for field in git(root, "worktree", "list", "--porcelain", "-z").stdout.split(b"\0"):
        if field.startswith(b"worktree "):
            path = Path(os.fsdecode(field[9:]))
        elif field.startswith(b"branch refs/heads/"):
            branch = os.fsdecode(field[18:])
        elif not field and path is not None:
            result.append((path, branch))
            path = None
            branch = None
    return result


def state_location(common):
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    if not state.is_absolute():
        raise ValueError("XDG_STATE_HOME 需要绝对路径")
    base = absolute(state / "devkit/intake")
    if base.exists():
        private(base)
    return base, base / hashlib.sha256(os.fsencode(common)).hexdigest()


def layout_at(root, base):
    if git(root, "cat-file", "-e", f"{base}:{LAYOUT}", required=False).returncode:
        return {}
    return tomllib.loads(content(root, base, LAYOUT))


def local_inboxes(root, layout, nodes):
    configured = layout.get("intake_inboxes", {})
    if not isinstance(configured, dict) or not set(configured) <= {"root", *nodes}:
        raise ValueError("投递目录必须属于项目根或固定登记的节点")
    inboxes = {}
    for node, raw in configured.items():
        path = Path(path_name(raw))
        if (
            (node == "root" and path.parts[0] == "modules")
            or (node != "root" and not path.is_relative_to(Path("modules") / node))
            or any(
                sub != node
                and path.is_relative_to(Path("modules") / sub)
                and (node == "root" or sub.startswith(node + "/"))
                for sub in nodes
            )
        ):
            raise ValueError("项目内投递目录超出登记区域")
        if any(path.is_relative_to(other) or other.is_relative_to(path) for other in inboxes.values()):
            raise ValueError("不同区域的投递目录重叠")
        inboxes[node] = path
    return {node: root / path for node, path in inboxes.items()}


def branches_for(root, nodes):
    refs = git(root, "for-each-ref", "--format=%(refname:short)", "refs/heads/feat", "refs/heads/change").stdout
    names = refs.decode().splitlines()
    return {
        node
        for node in nodes
        if f"feat/{node.replace('/', '-')}" in names
        or any(branch.startswith(f"change/{node.replace('/', '-')}/") for branch in names)
    }


def worktree_context(start):
    start = absolute(start)
    root = Path(os.fsdecode(git(start, "rev-parse", "--show-toplevel").stdout.rstrip(b"\n")))
    common = Path(
        os.fsdecode(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.rstrip(b"\n"))
    ).resolve(strict=True)
    if not (root / "docs/INDEX.md").is_file():
        raise ValueError("当前 Git 工作树没有 Kit 项目标记")
    info = common.stat()
    state_root, project = state_location(common)
    trees = worktree_entries(root)
    if any(
        state_root.is_relative_to(path) or path.is_relative_to(state_root) for path, _ in trees
    ) or common.is_relative_to(state_root):
        raise ValueError("收件状态必须在工作树与 Git 目录之外")
    if state_root.is_relative_to(common):
        raise ValueError("收件状态必须在 Git 目录之外")
    private(project)
    pointer = dispatch_context.current(root)
    assigned, problem = dispatch_context.recover(root)
    head = ownership.commit(root, "HEAD")
    actor = ticket_lanes.actor()
    base, work, allowed = head, {}, ()
    if pointer and not assigned:
        problem = problem or "派发指针不能核实，本会话只读"
    if assigned:
        problem = ""
        _, work = ticket_lanes.read_pointer(root)
        base = work["base"]
        if work.get("writer") != actor or not actor or work.get("stopped") or not work.get("generation"):
            problem = "本会话只读，未持有当前派发写权"
        plan = layout_at(root, base)
        if work.get("side"):
            allowed = tuple(ticket_gate.start(root, base, plan, assigned, work["ticket"])["lane"]["paths"])
        else:
            allowed = tuple(ownership.roots(ownership.load(root, base), assigned))
    nodes = registered_nodes(root, base)
    node = assigned or node_at(start, root, nodes)
    layout = layout_at(root, base)
    config = local_inboxes(root, layout, nodes)
    slot = f"node-{quote(node, safe='')}" if node else "root"
    default = project / "inbox" / slot
    store = project / "domains" / slot
    if work.get("side"):
        store /= f"ticket-{ticket_gate.ident(work['ticket'])}"
    if not pointer and not problem:
        owner = layout.get("intake_owner")
        if owner is None:
            owner = (
                git(root, "config", "--local", "--get", "devkit.intakeOwner", required=False).stdout.decode().strip()
            )
        if not actor or actor != owner:
            problem = "本会话只读，未匹配已登记的项目负责人"
        branch = next((name for path, name in trees if path == root), None)
        active = branches_for(root, nodes)
        branch_is_regional = branch and (
            branch.startswith(("integ/", "feat/"))
            or any(
                branch == f"feat/{n.replace('/', '-')}" or branch.startswith(f"change/{n.replace('/', '-')}/")
                for n in nodes
            )
        )
        if (
            not branch
            or branch_is_regional
            or (node and any(ownership.under(node, n) or ownership.under(n, node) for n in active))
        ):
            problem = "工作树或节点有在途、未知派发，缺少当前写权"
        allowed = (
            (f"modules/{node}/research/notes", f"modules/{node}/INDEX.md")
            if node
            else (
                "docs/research/notes",
                "docs/INDEX.md",
            )
        )
    inbox = config.get(node or "root", default)
    return Context(
        start,
        root,
        common,
        (info.st_dev, info.st_ino),
        base,
        state_root,
        store,
        default,
        inbox,
        node,
        pointer,
        actor,
        allowed,
        problem,
        tuple(path for path, _ in trees),
    )


def source_scope(ctx, source):
    source = absolute(source)
    if source.is_relative_to(ctx.default_inbox):
        private(ctx.default_inbox.parent)
        private(ctx.default_inbox)
        if source == ctx.default_inbox:
            raise ValueError("请选择当前投递目录内的单件资料")
        return source
    if source.is_relative_to(ctx.state_root) or ctx.state_root.is_relative_to(source):
        raise ValueError("投递路径与私有状态重叠或属于另一收件区域")
    for tree in ctx.worktrees:
        if not source.is_relative_to(tree) and not tree.is_relative_to(source):
            continue
        if tree != ctx.root or not source.is_relative_to(ctx.inbox) or source == ctx.inbox:
            raise ValueError("工作树内仅允许本区域已登记、受 Git 忽略的投递件")
        raw = source.relative_to(ctx.root).as_posix()
        if ctx.pointer and not any(ownership.under(raw, allowed) for allowed in ctx.allowed):
            raise ValueError("工作树内投递件超出固定派发写域")
        if (
            git(ctx.root, "ls-files", "-z", "--", raw).stdout
            or git(ctx.root, "check-ignore", "--no-index", "-q", "--", "./" + raw, required=False).returncode
        ):
            raise ValueError("投递件未被 Git 有效忽略，或已有跟踪成员；请使用仓外收件地址")
    # An explicit external path may be in another repository, which is outside this project.
    parent = next((p for p in (source, *source.parents) if p.is_dir()), None)
    if parent and not parent.is_relative_to(ctx.root):
        other = git(parent, "rev-parse", "--show-toplevel", required=False)
        if not other.returncode:
            raise ValueError("外部投递件位于另一 Git 工作树")
    if source.is_relative_to(ctx.common) or ctx.common.is_relative_to(source):
        raise ValueError("不能从 Git 目录收件")
    return source
