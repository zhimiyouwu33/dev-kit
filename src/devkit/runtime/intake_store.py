"""Commit, inspect and verify immutable intake objects."""

import hashlib
import os
import re
import tempfile
import time
from pathlib import Path

try:
    from . import intake_context, intake_export
    from .intake_read import verified_stamp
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
    import intake_export
    from intake_read import verified_stamp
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
    if path.is_symlink() or not path.is_file():
        raise ValueError("归档对象不存在或类型无效")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        return verified_stamp(stream, entry)


def manifest_path(ctx, manifest):
    kind = manifest["kind"]
    if kind not in {"file", "directory", "zip"}:
        raise ValueError("归档对象类型无效")
    return scope_path(ctx, "objects", kind, token(manifest["object"]) + ".json")


def commit_objects(ctx, stage, manifest):
    blobs = scope_path(ctx, "blobs")
    directory(blobs)
    stamps = {}
    for entry in {item["sha256"]: item for item in blob_entries(manifest)}.values():
        digest = entry["sha256"]
        candidate, existing = stage / digest, blobs / digest
        check_blob(candidate, entry)
        if not (existing.exists() or existing.is_symlink()):
            os.replace(candidate, existing)
        stamps[digest] = check_blob(existing, entry)
    path = manifest_path(ctx, manifest)
    directory(path.parent.parent)
    directory(path.parent)
    if path.exists() or path.is_symlink():
        if read(path) != manifest:
            raise ValueError("已存在的原件清单不同，请核实")
    else:
        write(path, manifest)
    return stamps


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
            stamps = commit_objects(active, stage, manifest)
            if existing and [existing["kind"], existing["object"]] == object_id:
                if existing["snapshot"] != snapshot or existing.get("verified_members") != stamps:
                    existing.update(snapshot=snapshot, verified_members=stamps)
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
                "verified_members": stamps,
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
        intake_export.export(ctx, row, ident, output)
    return {"id": ident, "object": row["object"], "verified": True}
