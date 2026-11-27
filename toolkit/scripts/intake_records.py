"""Private source receipts, project identity and regional write locks."""

import hashlib
import json
import os
import re
from contextlib import contextmanager

try:
    from . import intake_context, region_lock
    from .atomic_files import atomic
except ImportError:
    import intake_context
    import region_lock
    from atomic_files import atomic

HEX = re.compile(r"[a-f0-9]{64}")


def canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":"))


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def token(value):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise ValueError("需要完整 SHA-256 编号")
    return value


def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("私有收件记录不存在或类型无效")
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, data):
    atomic(path, canonical(data) + "\n")


def lock_context(ctx, owner):
    previous = ctx.authority(owner)
    return _locked(ctx, owner, previous)


@contextmanager
def _locked(ctx, owner, previous):
    with region_lock.region_lock(ctx.root):
        current = intake_context.worktree_context(ctx.start)
        if current.authority(owner) != previous:
            raise ValueError("收件准备期间写权或项目依据变化，请由当前写者重新核实")
        project = next(p for p in current.store.parents if p.parent == current.state_root)
        # Root and private state can be initialized only after revalidating authority.
        current.state_root.mkdir(mode=0o700, parents=True, exist_ok=True)
        for path in reversed((current.store, *current.store.parents)):
            if path.is_relative_to(project):
                directory(path)
        with region_lock.directory_lock(current.store):
            mark = project / "identity.json"
            if mark.exists() or mark.is_symlink():
                if read(mark) != list(current.identity):
                    raise ValueError("项目 Git 公共目录身份已变化，请核实原归档")
            else:
                write(mark, list(current.identity))
            directory(current.default_inbox.parent)
            directory(current.default_inbox)
            yield current


def directory(path):
    path.mkdir(mode=0o700, exist_ok=True)
    intake_context.absolute(path)
    intake_context.private(path)


def scope_path(ctx, *parts):
    path = intake_context.absolute(ctx.store.joinpath(*parts))
    for parent in (path.parent, *path.parent.parents):
        if parent.is_relative_to(ctx.state_root):
            intake_context.private(parent)
    project = next(p for p in ctx.store.parents if p.parent == ctx.state_root)
    mark = project / "identity.json"
    if (mark.exists() or mark.is_symlink()) and read(mark) != list(ctx.identity):
        raise ValueError("项目 Git 公共目录身份已变化，请核实原归档")
    return path


def source_record(ctx, ident):
    path = scope_path(ctx, "sources", token(ident) + ".json")
    if not path.is_file():
        raise ValueError("当前收件权限域没有这个来源号")
    row = read(path)
    if row.get("id") != ident:
        raise ValueError("来源记录与编号不符")
    return row


def receipts(ctx):
    folder = scope_path(ctx, "sources")
    if not folder.exists():
        return
    intake_context.private(folder)
    for path in sorted(folder.glob("*.json")):
        yield source_record(ctx, path.stem)


def current_receipts(rows):
    superseded = {row["previous"] for row in rows}
    heads = {}
    for row in rows:
        if row["id"] not in superseded:
            if row["origin"] in heads:
                raise ValueError("同一投递路径有多个当前版本，请核对来源历史")
            heads[row["origin"]] = row
    if set(heads) != {row["origin"] for row in rows}:
        raise ValueError("来源历史缺少当前版本")
    return heads


def source_key(source):
    return hashlib.sha256(os.fsencode(source)).hexdigest()
