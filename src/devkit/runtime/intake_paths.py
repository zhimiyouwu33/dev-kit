"""Resolve Git worktrees, private paths and per-region inbox settings."""

import hashlib
import os
import re
import stat
import subprocess
import tomllib
from pathlib import Path

try:
    from . import dispatch_context
    from .design_inputs import content, path_name
except ImportError:
    import dispatch_context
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
