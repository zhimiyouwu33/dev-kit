"""Commit, inspect and verify immutable intake objects."""

import hashlib
import os
import re
import shutil
import tempfile
import time
from pathlib import Path

try:
    from . import intake_context, receive_zip
    from .intake_records import (
        current_receipts,
        directory,
        fingerprint,
        lock_context,
        read,
        receipts,
        scope_path,
        source_key,
        source_record,
        token,
        write,
    )
    from .intake_snapshot import inventory, path_ignored, prepare, staging_parent
except ImportError:
    import intake_context
    import receive_zip
    from intake_records import (
        current_receipts,
        directory,
        fingerprint,
        lock_context,
        read,
        receipts,
        scope_path,
        source_key,
        source_record,
        token,
        write,
    )
    from intake_snapshot import inventory, path_ignored, prepare, staging_parent

RULE = "utf8-paragraphs-1"

MAX_TEXT = 2 * 1024**2

MAX_SEGMENTS = 8192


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
            history = [row for row in receipts(active) if row["origin"] == origin]
            existing = current_receipts(history).get(origin)
            object_id = [manifest["kind"], manifest["object"]]
            snapshot = fingerprint(states)
            commit_objects(active, stage, manifest)
            if existing and [existing["kind"], existing["object"]] == object_id:
                if existing["snapshot"] != snapshot:
                    existing["snapshot"] = snapshot
                    write(scope_path(active, "sources", existing["id"] + ".json"), existing)
                return {
                    **existing,
                    "reused": True,
                    "current": True,
                    "analysis": {
                        **existing["analysis"],
                        "files_computed": 0,
                        "segments_computed": 0,
                    },
                }
            previous = existing["id"] if existing else None
            ident = fingerprint([origin, *object_id, previous] if previous else [origin, *object_id])
            entry = scope_path(active, "sources", ident + ".json")
            if entry.exists() or entry.is_symlink():
                raise ValueError("新增投递与已有版本编号冲突，请核对来源历史")
            row = {
                **manifest,
                "id": ident,
                "origin": origin,
                "original_name": source.name,
                "source": str(source),
                "previous": previous,
                "snapshot": snapshot,
                "received_at": time.time_ns(),
                "status": "received",
                "analysis": analyze(active, manifest["members"]),
                "models": 0,
            }
            directory(entry.parent)
            write(entry, row)
            return {**row, "current": True}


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
