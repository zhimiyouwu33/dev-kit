"""Build bounded local indexes and return version-specific official source locations."""

import gzip
import hashlib
import heapq
import io
import json
import re
from pathlib import PurePosixPath

from devkit.core import asset_package as package
from devkit.core import asset_store
from devkit.core.asset_git import COMMIT, read_bounded, scope_path, source_url
from devkit.runtime import intake_paths

DECLARATION = re.compile(r"^(?:async\s+)?(?:class|def|from|import)\s|^\.\.\s+\w+:[\w-]+::")
REFERENCE = re.compile(r"`|\b[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+\b|\b[a-z]+_[a-z_]+\b")
MAX_COMPRESSED_INDEX_BYTES = 4 * 1024**2
MAX_INDEX_BYTES = 12 * 1024**2
MAX_EXCERPT = 240
MAX_HITS = 20
PRIORITY = {"heading": 8, "api": 7, "reference": 5, "text": 3, "path": 1}


def index_member(commit):
    return f"official-index/{commit}.json.gz"


def original_member(commit, name):
    return f"official/{commit}/{name}"


def classify_line(text, suffix):
    if text.startswith("#") and suffix in {".md", ".rst", ".txt"}:
        return "heading"
    if DECLARATION.search(text):
        return "api"
    if REFERENCE.search(text):
        return "reference"
    if suffix in {".md", ".rst", ".txt"} and len(text) >= 24 and any(char.isalpha() for char in text):
        return "text"
    return None


def excerpts(body, name):
    suffix = PurePosixPath(name).suffix.lower()
    rows = [[1, "path", ""]]
    for number, line in enumerate(body.splitlines(), 1):
        snippet = line.strip()[:MAX_EXCERPT]
        kind = classify_line(snippet, suffix)
        if kind:
            rows.append([number, kind, snippet])
    return rows


def load_index(files, commit, upstream, manifest=None):
    name = index_member(commit)
    compressed = read_bounded(files / name, MAX_COMPRESSED_INDEX_BYTES)
    if manifest is not None and hashlib.sha256(compressed).hexdigest() != manifest.get(name):
        raise ValueError("官方索引与接收资产清单不符")
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
        data = stream.read(MAX_INDEX_BYTES + 1)
    if len(data) > MAX_INDEX_BYTES:
        raise ValueError("官方索引解压后超过字节上限")
    index = json.loads(data, object_pairs_hook=package.pairs)
    if not isinstance(index, dict) or not isinstance(index.get("documents"), dict):
        raise ValueError("官方索引必须包含文档映射")
    if index["format"] != 1 or index["commit"] != commit or source_url(index["upstream"]) != source_url(upstream):
        raise ValueError("官方索引格式、来源或固定版本不符")
    for name, record in index["documents"].items():
        scope_path(name)
        if not isinstance(record, dict) or not isinstance(record.get("rows"), list):
            raise ValueError("官方索引文档缺少行清单")
        if record["rows"][:1] != [[1, "path", ""]]:
            raise ValueError("官方索引文档缺少路径记录")
        if not COMMIT.fullmatch(record["blob"]):
            raise ValueError("官方索引对象无效")
        if manifest is not None and original_member(commit, name) not in manifest:
            raise ValueError("官方索引包含未接收成员")
        previous_line = 0
        for number, kind, snippet in record["rows"]:
            if (
                type(number) is not int
                or number < max(previous_line, 1)
                or kind not in PRIORITY
                or not isinstance(snippet, str)
                or len(snippet) > MAX_EXCERPT
            ):
                raise ValueError("官方索引片段无效")
            previous_line = number
    return index["documents"], len(compressed)


def find(ctx, ident, revision, version, query, limit):
    if not package.SHA.fullmatch(revision) or not 1 <= limit <= MAX_HITS or not 1 <= len(query.strip()) <= 120:
        raise ValueError("查询需要完整资产修订、1–120 字符及 1–20 条命中上限")
    folder = asset_store.selected(ctx, ident) / revision
    manifest = read_bounded(folder / "asset.json", package.MAX_MANIFEST)
    spec = json.loads(manifest, object_pairs_hook=package.pairs)
    package.validate(spec)
    if spec["id"] != ident or package.revision(spec) != revision:
        raise ValueError("已接入修订与原指纹不符")
    if version not in spec["versions"]:
        raise ValueError("查询版本未包含在固定资产修订")
    commit = spec["versions"][version]
    files = intake_paths.absolute(folder / "files")
    docs, index_bytes = load_index(files, commit, spec["upstream"], spec["files"])
    terms = query.casefold().split()
    phrase = query.strip().casefold()
    scored = []
    for name, record in docs.items():
        path_text = name.casefold()
        is_doc = PurePosixPath(name).suffix.lower() in {".md", ".rst", ".txt"}
        section = None
        for line, kind, snippet in record["rows"]:
            if kind == "heading":
                section = {"line": line, "title": snippet.lstrip("#").strip()}
            body = snippet.casefold()
            if kind != "path" and not any(term in body for term in terms):
                continue
            if not all(term in body or term in path_text for term in terms):
                continue
            priority = PRIORITY[kind] + 10 * is_doc + 4 * (phrase in body)
            scored.append(
                (
                    -priority,
                    name,
                    line,
                    {
                        "path": name,
                        "member": original_member(commit, name),
                        "line": line,
                        "kind": kind,
                        "snippet": snippet,
                        "section": section,
                    },
                )
            )
    best = heapq.nsmallest(limit, scored, key=lambda item: item[:3])
    hits = [item[3] for item in best]
    for hit in hits:
        hit["file"] = str(intake_paths.absolute(files / hit["member"]))
    return {
        "id": ident,
        "revision": revision,
        "version": version,
        "commit": commit,
        "files_directory": str(files),
        "manifest_bytes_read": len(manifest),
        "index_files_read": 1,
        "index_bytes_read": index_bytes,
        "original_bytes_read": 0,
        "hits": hits,
    }
