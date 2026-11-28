"""Incrementally synchronize official documents at fixed Git commits."""

import gzip
import os
import tempfile
from pathlib import Path

from devkit.core import asset_package as package
from devkit.core.asset_git import (
    COMMIT,
    MAX_FILE_BYTES,
    decode_blob,
    git_blob,
    read_bounded,
    repository_format,
    tree_files,
)
from devkit.core.asset_index import (
    MAX_COMPRESSED_INDEX_BYTES,
    MAX_EXCERPT,
    MAX_INDEX_BYTES,
    excerpts,
    index_member,
    load_index,
    original_member,
)
from devkit.runtime import intake_paths


def previous_state(previous, prior_commit, upstream):
    if previous is None:
        if prior_commit is not None:
            raise ValueError("--previous-commit 需要 --previous")
        return None, None, {}, 0, False
    previous = intake_paths.absolute(previous)
    files = intake_paths.absolute(previous / "files")
    descriptor = intake_paths.absolute(previous / "asset.json")
    manifest = None
    received = False
    if descriptor.exists():
        spec = package.load(descriptor)
        package.validate(spec, author=True)
        if isinstance(spec["files"], dict):
            manifest = spec["files"]
            received = previous.name == package.revision(spec)
    if prior_commit is None:
        names = intake_paths.absolute(files / "official-index").glob("*.json.gz")
        commits = [pin for path in names if COMMIT.fullmatch(pin := path.name.removesuffix(".json.gz"))]
        if len(commits) != 1:
            raise ValueError("旧修订有多个或没有索引，请提供 --previous-commit")
        prior_commit = commits[0]
    if not COMMIT.fullmatch(prior_commit):
        raise ValueError("旧索引需要完整 Git 提交号")
    docs, index_bytes = load_index(files, prior_commit, upstream, manifest)
    return files, prior_commit, docs, index_bytes, received


def check_reused_rows(rows, body):
    lines = body.splitlines()
    for number, kind, text in rows:
        if [number, kind, text] == [1, "path", ""]:
            continue
        if not 0 < number <= len(lines) or text != lines[number - 1].strip()[:MAX_EXCERPT]:
            raise ValueError("旧索引片段与固定原件不符")


def sync(repository, output, upstream, commit, paths, extensions, *, snapshot=None, previous=None, prior_commit=None):
    repository = intake_paths.absolute(repository)
    output = intake_paths.absolute(output)
    if output.exists():
        raise ValueError("同步输出已存在，请指定新目录")
    algorithm = repository_format(repository, upstream, commit)
    eligible = tree_files(repository, commit, paths, extensions)
    if snapshot is not None:
        snapshot = intake_paths.absolute(snapshot)
        if not snapshot.is_dir():
            raise ValueError("来源快照目录不存在")
    prior_files, prior_commit, old, prior_index_bytes, received = previous_state(previous, prior_commit, upstream)
    report = dict(
        upstream=upstream,
        commit=commit,
        previous_commit=prior_commit,
        directory=str(output),
        added=[],
        changed=[],
        removed=sorted(old.keys() - eligible.keys()),
        reused=[],
        upstream_bytes_read=0,
        upstream_files_read=0,
        reused_bytes_read=0,
        previous_index_bytes_read=prior_index_bytes,
    )
    documents = {}
    total_bytes = 0
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        draft = Path(temp) / "sync"
        for name, oid in sorted(eligible.items()):
            previous_record = old.get(name)
            if previous_record is not None and previous_record["blob"] == oid:
                data = read_bounded(prior_files / original_member(prior_commit, name), MAX_FILE_BYTES)
                body = decode_blob(data, oid, algorithm, name)
                rows = previous_record["rows"]
                if received:
                    check_reused_rows(rows, body)
                elif rows != excerpts(body, name):
                    raise ValueError(f"旧同步索引与固定原件的可检索行不一致：{name}")
                report["reused"].append(name)
                report["reused_bytes_read"] += len(data)
            else:
                data = (
                    read_bounded(snapshot / name, MAX_FILE_BYTES) if snapshot is not None else git_blob(repository, oid)
                )
                body = decode_blob(data, oid, algorithm, name)
                rows = excerpts(body, name)
                report["changed" if previous_record else "added"].append(name)
                report["upstream_files_read"] += 1
                report["upstream_bytes_read"] += len(data)
            total_bytes += len(data)
            if total_bytes > package.MAX_BYTES:
                raise ValueError("官方原件超出总字节上限")
            documents[name] = {"blob": oid, "rows": rows}
            path = draft / "files" / original_member(commit, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        path = draft / "files" / index_member(commit)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = package.encoded({"format": 1, "commit": commit, "upstream": upstream, "documents": documents})
        if len(data) > MAX_INDEX_BYTES:
            raise ValueError("官方索引超出字节上限")
        compressed = gzip.compress(data, mtime=0)
        if len(compressed) > MAX_COMPRESSED_INDEX_BYTES or total_bytes + len(compressed) > package.MAX_BYTES:
            raise ValueError("官方资产超出字节上限")
        path.write_bytes(compressed)
        if output.exists():
            raise ValueError("同步输出已存在，请指定新目录")
        os.rename(draft, output)
    return report | {"index_bytes_written": len(compressed), "original_bytes_written": total_bytes}
