"""Private intake snapshots, content facts and source receipts."""

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
import zipfile
from contextlib import contextmanager
from pathlib import Path

try:
    from . import intake_context, receive_zip, region_lock
    from .atomic_files import atomic
except ImportError:
    import intake_context
    import receive_zip
    import region_lock
    from atomic_files import atomic

HEX = re.compile(r"[a-f0-9]{64}")
RULE = "utf8-paragraphs-1"
MAX_TEXT = 2 * 1024**2
MAX_SEGMENTS = 8192
CHUNK = 1024**2
DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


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


def source_key(source):
    return hashlib.sha256(os.fsencode(source)).hexdigest()


def stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def member_name(name):
    if (
        name in {".", ".."}
        or "\\" in name
        or ":" in name
        or any(ord(c) < 32 or 127 <= ord(c) < 160 or 0xD800 <= ord(c) <= 0xDFFF for c in name)
    ):
        raise ValueError("目录含不可安全归档的成员名称")
    return name


def crawl(fd, path, stage, rows, stamps, total, scoped_check=None):
    names = os.listdir(fd)
    if len(names) > receive_zip.MAX_ENTRIES - len(rows):
        raise ValueError("投递目录超出条目上限")
    seen = set()
    for name in sorted(names):
        rel = "/".join(filter(None, (path, member_name(name))))
        key = receive_zip.path_key(name)
        if key in seen:
            raise ValueError("目录成员存在大小写或 Unicode 路径碰撞")
        seen.add(key)
        if scoped_check:
            scoped_check(rel)
        info = os.stat(name, dir_fd=fd, follow_symlinks=False)
        stamps[rel] = stamp(info)
        if stat.S_ISDIR(info.st_mode):
            rows.append({"kind": "directory", "path": rel})
            child = os.open(name, DIRECTORY_FLAGS, dir_fd=fd)
            try:
                if stamp(os.fstat(child)) != stamps[rel]:
                    raise ValueError("投递目录在读取期间变化")
                crawl(child, rel, stage, rows, stamps, total, scoped_check)
            finally:
                os.close(child)
        elif stat.S_ISREG(info.st_mode):
            total[0] += info.st_size
            if total[0] > receive_zip.MAX_BYTES:
                raise ValueError("投递目录超出读取容量")
            item = {"kind": "file", "path": rel, "size": info.st_size}
            if stage is not None:
                item["sha256"] = copy_member(fd, name, info, stage)
            rows.append(item)
        else:
            raise ValueError("目录中只允许普通文件和目录")
        if len(rows) > receive_zip.MAX_ENTRIES:
            raise ValueError("投递目录超出条目上限")


def copy_member(parent, name, info, stage):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(name, flags, dir_fd=parent)
    scratch = stage / ".copy"
    h = hashlib.sha256()
    with os.fdopen(fd, "rb") as stream, scratch.open("wb") as output:
        if stamp(os.fstat(fd)) != stamp(info):
            raise ValueError("投递件在读取期间变化")
        count = 0
        while chunk := stream.read(CHUNK):
            count += len(chunk)
            if count > info.st_size:
                raise ValueError("投递件在读取期间变化")
            output.write(chunk)
            h.update(chunk)
        if count != info.st_size or stamp(os.fstat(fd)) != stamp(info):
            raise ValueError("投递件在读取期间变化")
    key = h.hexdigest()
    target = stage / key
    if not target.exists():
        os.replace(scratch, target)
    else:
        scratch.unlink()
    return key


@contextmanager
def open_parent(source):
    fd = os.open(source.anchor, DIRECTORY_FLAGS)
    try:
        for part in source.parts[1:-1]:
            child = os.open(part, DIRECTORY_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = child
        yield fd
    finally:
        os.close(fd)


def inventory(source, stage=None, scoped_check=None):
    if not source.name:
        raise ValueError("投递位置需要文件名或目录名")
    member_name(source.name)
    with open_parent(source) as parent:
        info = os.stat(source.name, dir_fd=parent, follow_symlinks=False)
        states = {"": stamp(info)}
        rows = []
        if stat.S_ISDIR(info.st_mode):
            fd = os.open(source.name, DIRECTORY_FLAGS, dir_fd=parent)
            try:
                if stamp(os.fstat(fd)) != states[""]:
                    raise ValueError("投递目录在读取期间变化")
                crawl(fd, "", stage, rows, states, [0], scoped_check)
            finally:
                os.close(fd)
            return "directory", rows, states
        if not stat.S_ISREG(info.st_mode) or info.st_size > receive_zip.MAX_BYTES:
            raise ValueError("投递件需要是范围内的普通文件或目录")
        item = {"kind": "file", "path": "", "size": info.st_size}
        if stage is not None:
            item["sha256"] = copy_member(parent, source.name, info, stage)
        return "file", [item], states


def zip_manifest(stage, raw):
    expanded = stage / ".expanded"
    hashes = receive_zip.unpack(stage / raw["sha256"], expanded)
    rows = []
    for path in sorted(expanded.rglob("*")):
        rel = path.relative_to(expanded).as_posix()
        if path.is_file():
            digest = hashes[rel]
            rows.append({"kind": "file", "path": rel, "size": path.stat().st_size, "sha256": digest})
            if not (stage / digest).exists():
                os.replace(path, stage / digest)
        else:
            rows.append({"kind": "directory", "path": rel})
    return rows


def path_ignored(ctx, source, paths):
    if not source.is_relative_to(ctx.root) or not paths:
        return
    inputs = b"".join(os.fsencode((source / p).relative_to(ctx.root)) + b"\0" for p in paths)
    result = subprocess.run(
        ["git", "--no-optional-locks", "check-ignore", "--no-index", "--stdin", "-z"],
        cwd=ctx.root,
        input=inputs,
        capture_output=True,
    )
    if result.returncode or set(result.stdout.split(b"\0")) != set(inputs.split(b"\0")):
        raise ValueError("投递目录存在 Git 未有效忽略的成员，请使用仓外收件地址")


def staging_parent(ctx):
    # The nearest existing ancestor of the destination is on the correct filesystem
    # for a new store. Existing mounts are handled by staging within the private domain.
    return next(p for p in (ctx.store, *ctx.store.parents) if p.is_dir())


def prepare(ctx, source, stage):
    if source.is_relative_to(ctx.root):
        # Refuse ignored directories with an unignored child before opening any member.
        path_ignored(ctx, source, inventory(source)[2])
    kind, members, states = inventory(source, stage)
    path_ignored(ctx, source, states)
    if kind == "directory":
        digest = fingerprint(sorted(members, key=lambda p: p["path"]))
        raw = None
    else:
        raw = members[0]
        digest = raw["sha256"]
        if source.suffix.casefold() == ".zip" or zipfile.is_zipfile(stage / digest):
            kind, members = "zip", zip_manifest(stage, raw)
    return {"kind": kind, "object": digest, "raw": raw, "members": members}, states


def blob_entries(manifest):
    return [entry for entry in manifest["members"] if entry["kind"] == "file"] + (
        [manifest["raw"]] if manifest["raw"] else []
    )


def check_blob(path, entry):
    if (
        path.is_symlink()
        or not path.is_file()
        or path.stat().st_size != entry["size"]
        or (receive_zip.digest(path) != entry["sha256"])
    ):
        raise ValueError("归档对象摘要不符，需要人工核实")


def manifest_path(ctx, manifest):
    kind = manifest["kind"]
    if kind not in {"file", "directory", "zip"}:
        raise ValueError("归档对象类型无效")
    return scope_path(ctx, "objects", kind, token(manifest["object"]) + ".json")


def commit_objects(ctx, stage, manifest):
    blobs = scope_path(ctx, "blobs")
    directory(blobs)
    for entry in {item["sha256"]: item for item in blob_entries(manifest)}.values():
        digest = entry["sha256"]
        candidate, existing = stage / digest, blobs / digest
        check_blob(candidate, entry)
        if existing.exists() or existing.is_symlink():
            check_blob(existing, entry)
        else:
            os.replace(candidate, existing)
    path = manifest_path(ctx, manifest)
    directory(path.parent.parent)
    directory(path.parent)
    if path.exists() or path.is_symlink():
        if read(path) != manifest:
            raise ValueError("已存在的原件清单不同，请核实")
    else:
        write(path, manifest)


def analyze(ctx, members):
    """Only intrinsic facts are shared, keyed by rule version and content SHA-256."""
    facts = scope_path(ctx, "facts")
    directory(facts)
    directory(facts / RULE)
    directory(facts / RULE / "files")
    directory(facts / RULE / "segments")
    data = {"rule": RULE, "files_computed": 0, "segments_computed": 0, "files": [], "unread": []}
    for member in members:
        if member["kind"] != "file":
            continue
        digest, path = member["sha256"], member["path"]
        fact = facts / RULE / "files" / (digest + ".json")
        if fact.exists() or fact.is_symlink():
            result = read(fact)
        else:
            blob = scope_path(ctx, "blobs", digest)
            result = extract(blob, member["size"], facts / RULE / "segments", data)
            write(fact, result)
            data["files_computed"] += 1
        if unread := result.get("unread"):
            data["unread"].append({"path": path, "reason": unread})
        else:
            data["files"].append({"path": path, "sha256": digest, "segments": result["segments"]})
    return data


def extract(blob, size, segments, counts):
    if size > MAX_TEXT:
        return {"unread": "analysis_size_limit"}
    try:
        text = blob.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        return {"unread": "binary_or_non_utf8"}
    if any(ord(c) < 32 and c not in "\t\r\n" for c in text):
        return {"unread": "binary"}
    locations = []
    for segment in re.finditer(r"\S[^\n]*(?:\n(?![\t\r ]*\n)[^\n]+)*", text):
        if len(locations) == MAX_SEGMENTS:
            return {"unread": "analysis_segment_limit"}
        content = segment.group().rstrip()
        digest = hashlib.sha256(content.encode()).hexdigest()
        entry = segments / (digest + ".json")
        if not entry.exists() and not entry.is_symlink():
            write(entry, {"sha256": digest, "characters": len(content)})
            counts["segments_computed"] += 1
        locations.append({"sha256": digest, "start": segment.start(), "end": segment.start() + len(content)})
    return {"segments": locations}


def receive(ctx, raw_source, owner):
    ctx.authority(owner)
    source = intake_context.source_scope(ctx, raw_source)
    with tempfile.TemporaryDirectory(prefix=".devkit-intake-", dir=staging_parent(ctx)) as temporary:
        stage = Path(temporary)
        manifest, states = prepare(ctx, source, stage)
        with lock_context(ctx, owner) as active:
            intake_context.source_scope(active, source)
            if inventory(source)[2] != states:
                raise ValueError("投递件在读取期间变化，请保留原件并重试")
            path_ignored(active, source, states)
            origin = source_key(source)
            ident = fingerprint([origin, manifest["kind"], manifest["object"]])
            entry = scope_path(active, "sources", ident + ".json")
            commit_objects(active, stage, manifest)
            if entry.exists() or entry.is_symlink():
                existing = source_record(active, ident)
                if existing["snapshot"] != fingerprint(states):
                    existing["snapshot"] = fingerprint(states)
                    write(entry, existing)
                return {
                    **existing,
                    "reused": True,
                    "analysis": {
                        **existing["analysis"],
                        "files_computed": 0,
                        "segments_computed": 0,
                    },
                }
            history = [row for row in receipts(active) if row["origin"] == origin]
            previous = max(history, key=lambda row: row["received_at"])["id"] if history else None
            row = {
                **manifest,
                "id": ident,
                "origin": origin,
                "original_name": source.name,
                "source": str(source),
                "previous": previous,
                "snapshot": fingerprint(states),
                "received_at": time.time_ns(),
                "status": "received",
                "analysis": analyze(active, manifest["members"]),
                "models": 0,
            }
            directory(entry.parent)
            write(entry, row)
            return row


def verify(ctx, ident, output=None):
    row = source_record(ctx, ident)
    manifest = read(manifest_path(ctx, row))
    if any(row[key] != manifest[key] for key in ("kind", "object", "raw", "members")):
        raise ValueError("原件清单与来源记录不符")
    calculated = (
        fingerprint(sorted(manifest["members"], key=lambda p: p["path"]))
        if manifest["kind"] == "directory"
        else manifest["raw"]["sha256"]
    )
    if calculated != manifest["object"]:
        raise ValueError("原件身份与清单摘要不符")
    for entry in blob_entries(manifest):
        check_blob(scope_path(ctx, "blobs", token(entry["sha256"])), entry)
    if output is not None:
        # Export never writes into a worktree or another intake scope.
        output = intake_context.absolute(output)
        intake_context.source_scope(ctx, output)
        if any(output.is_relative_to(path) for path in (*ctx.worktrees, ctx.state_root)):
            raise ValueError("请导出到当前工作树和私有状态以外的新位置")
        if row["raw"]:
            blob = scope_path(ctx, "blobs", row["raw"]["sha256"])
            with tempfile.TemporaryDirectory(prefix=".devkit-intake-export-", dir=output.parent) as temp:
                draft = Path(temp) / "export"
                copy_private(blob, draft)
                os.link(draft, output)
        else:
            output.mkdir(mode=0o700)
            try:
                for member in row["members"]:
                    rel = Path(member["path"])
                    if rel.is_absolute() or ".." in rel.parts:
                        raise ValueError("原件清单包含外部路径")
                    dest = output / rel
                    if member["kind"] == "directory":
                        dest.mkdir(mode=0o700)
                    else:
                        copy_private(scope_path(ctx, "blobs", member["sha256"]), dest)
            except BaseException:
                shutil.rmtree(output)
                raise
    return {"id": ident, "object": row["object"], "verified": True}


def copy_private(source, destination):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    with source.open("rb") as original, os.fdopen(os.open(destination, flags, 0o600), "wb") as exported:
        shutil.copyfileobj(original, exported)


def publication_paths(ctx, ident):
    folder = scope_path(ctx, "publications", token(ident))
    intake_context.private(folder)
    return sorted(folder.glob("*.json"))


def scan(ctx, path=None):
    inbox = intake_context.absolute(ctx.inbox)
    gap = None
    if inbox == ctx.default_inbox:
        intake_context.private(inbox.parent)
        intake_context.private(inbox)
    elif not inbox.exists():
        gap, inbox = "项目约定的投递目录不存在", ctx.default_inbox
    else:
        try:
            # A worktree's ignored inbox itself must contain no tracked paths.
            raw = inbox.relative_to(ctx.root).as_posix()
            tracked = intake_context.git(ctx.root, "ls-files", "-z", "--", raw).stdout
            result = intake_context.git(ctx.root, "check-ignore", "--no-index", "-q", "--", "./" + raw, required=False)
            if tracked or result.returncode:
                raise ValueError("项目约定投递目录未受 Git 有效忽略，或已有跟踪成员")
        except ValueError as exc:
            gap, inbox = str(exc), ctx.default_inbox
    candidates = [Path(path)] if path else sorted(inbox.iterdir()) if inbox.is_dir() else []
    if len(candidates) > receive_zip.MAX_ENTRIES:
        raise ValueError("投递队列超出盘点条目上限，请按路径单独检查")
    pending, blocked = [], []
    known = {}
    for row in receipts(ctx):
        known.setdefault(row["origin"], set()).add(row["snapshot"])
    for candidate in candidates:
        try:
            source = intake_context.source_scope(ctx, candidate)
            states = inventory(source)[2]
            path_ignored(ctx, source, states)
            if fingerprint(states) not in known.get(source_key(source), ()):
                pending.append(str(source))
        except (OSError, ValueError) as exc:
            blocked.append({"path": str(candidate), "reason": str(exc)})
    publications = scope_path(ctx, "publications")
    intake_context.private(publications)
    index_pending = (
        [
            {"id": folder.name, "topic": path.stem}
            for folder in sorted(publications.iterdir())
            if HEX.fullmatch(folder.name)
            for path in publication_paths(ctx, folder.name)
            if read(path)["status"] == "pending"
        ]
        if publications.is_dir()
        else []
    )
    return {
        "inbox": str(inbox),
        "region": ctx.node or "root",
        "pending": pending,
        "blocked": blocked,
        "index_pending": index_pending,
        "gap": gap,
        "write_blocked": ctx.problem or None,
        "models": 0,
    }


def hook_notice(start, root):
    """Entry shared by trusted local hooks. Show counts only, with no model calls or writes."""
    if not (root / ".git").exists():
        return ""
    try:
        context = intake_context.worktree_context(start)
        if context.root != root:
            return ""
        result = scan(context)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError):
        return ""
    pending, blocked, indexes = (len(result[k]) for k in ("pending", "blocked", "index_pending"))
    if not (pending or blocked or indexes or result["gap"]):
        return ""
    return (
        f"本区资料投递 {pending} 件，受阻 {blocked} 件，待修索引 {indexes} 份。"
        "使用 devkit intake scan 查看；收件和发布须有当前写权。"
    )
