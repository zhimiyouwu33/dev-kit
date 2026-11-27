"""Read ordinary files, directories and archives into verified staging."""

import hashlib
import os
import stat
import subprocess
import zipfile
from contextlib import contextmanager

try:
    from . import receive_zip
    from .intake_records import fingerprint
except ImportError:
    import receive_zip
    from intake_records import fingerprint

CHUNK = 1024**2

DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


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
