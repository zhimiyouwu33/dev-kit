"""Sync and search documentation from explicitly pinned upstream Git trees."""

import gzip
import hashlib
import heapq
import io
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from devkit.core import asset_package as package
from devkit.core import asset_store
from devkit.runtime import intake_paths, receive_zip

COMMIT = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
TEXT_TYPES = {".md", ".rst", ".txt", ".py", ".pyi"}
PRIVATE = re.compile(
    r"(?:^|[._-])(?:privates?|secrets?|credentials?|passwords?|tokens?|vendor(?:ed)?|third[-_]?party)(?:$|[._-])",
    re.IGNORECASE,
)
SENSITIVE = re.compile(
    rb"-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:gh[pousr]_|github_pat_)[a-zA-Z0-9_]{30,}|"
    rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bsk_(?:live|test)_[a-zA-Z0-9]{20,}"
)
DECLARATION = re.compile(r"^(?:async\s+)?(?:class|def|from|import)\s|^\.\.\s+\w+:[\w-]+::")
REFERENCE = re.compile(r"`|\b[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]+)+\b|\b[a-z]+_[a-z_]+\b")
MAX_FILE_BYTES = 2 * 1024**2
MAX_COMPRESSED_INDEX_BYTES = 4 * 1024**2
MAX_INDEX_BYTES = 12 * 1024**2
MAX_EXCERPT = 240
MAX_HITS = 20
PRIORITY = {"heading": 8, "api": 7, "reference": 5, "text": 3, "path": 1}


def source_url(value):
    parsed = urlsplit(value)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or not parsed.path.strip("/")
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or any(char.isspace() or ord(char) < 32 or char == "\\" for char in value)
    ):
        raise ValueError("来源应为不带凭据的官方 HTTPS 仓库 URL")
    return value.rstrip("/").removesuffix(".git")


def git(repository, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1")
    cmd = [
        "git",
        "--no-optional-locks",
        "--literal-pathspecs",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.quotePath=false",
        "-c",
        "protocol.allow=never",
        "-C",
        str(repository),
    ]
    result = subprocess.run([*cmd, *args], capture_output=True, env=env, check=False)
    if result.returncode:
        raise ValueError(f"Git {args[0]} 无法读取固定本地来源")
    return result.stdout


def repository_format(repository, upstream, commit):
    if not COMMIT.fullmatch(commit):
        raise ValueError("需要完整 Git 提交号")
    if not repository.is_dir():
        raise ValueError("缺少显式 Git 仓库")
    is_bare = git(repository, "rev-parse", "--is-bare-repository").strip() == b"true"
    root_arg = "--absolute-git-dir" if is_bare else "--show-toplevel"
    if Path(os.fsdecode(git(repository, "rev-parse", root_arg).rstrip(b"\n"))) != repository:
        raise ValueError("来源必须指向裸仓库或工作树根目录")
    origin = git(repository, "config", "--local", "--no-includes", "--get-all", "remote.origin.url")
    if source_url(origin.decode().strip()) != source_url(upstream):
        raise ValueError("本地 origin 与官方来源不符")
    if not is_bare:
        config_names = git(repository, "config", "--name-only", "--list").splitlines()
        if any(name.lower().startswith(b"filter.") for name in config_names):
            raise ValueError("带外部文件过滤器的工作树请改用裸仓库")
        if git(repository, "status", "--porcelain=v1", "-z", "--ignore-submodules=all"):
            raise ValueError("Git 工作树有未提交内容")
    if git(repository, "cat-file", "-t", commit).strip() != b"commit":
        raise ValueError("固定对象必须是提交")
    return git(repository, "rev-parse", "--show-object-format").decode().strip()


def scope_path(value):
    name = package.file_name(value)
    if any(PRIVATE.search(part) for part in PurePosixPath(name).parts):
        raise ValueError("官方路径白名单包含私有或第三方路径")
    return name


def tree_files(repository, commit, paths, extensions):
    if not paths:
        raise ValueError("需要显式指定官方路径白名单")
    suffixes = set(extensions)
    if not suffixes or suffixes - TEXT_TYPES:
        raise ValueError("需要显式指定支持的文档扩展名")
    allowed = {}
    for path in paths:
        name, separator, scoped = path.partition("=")
        selected = set(scoped.split(",")) if separator else suffixes
        if not selected or selected - suffixes:
            raise ValueError("路径限定扩展名必须属于 --extension 白名单")
        allowed.setdefault(scope_path(name), set()).update(selected)
    found = {}
    seen = set()
    matched_paths = set()
    data = git(repository, "ls-tree", "-r", "-z", commit, "--", *sorted(allowed))
    for item in data.split(b"\0")[:-1]:
        info, raw_name = item.split(b"\t", 1)
        mode, kind, blob = info.decode("ascii").split()
        name = raw_name.decode("utf-8")
        scopes = {path for path in allowed if name == path or name.startswith(path + "/")}
        matched_paths.update(scopes)
        path = PurePosixPath(name)
        if mode not in {"100644", "100755"} and name in allowed:
            raise ValueError(f"白名单包含链接或特殊 Git 成员：{name}")
        if not any(path.suffix.lower() in allowed[scope] for scope in scopes):
            continue
        if any(part.startswith(".") or PRIVATE.search(part) for part in path.parts):
            continue
        scope_path(name)
        if mode not in {"100644", "100755"} or kind != "blob" or not COMMIT.fullmatch(blob):
            raise ValueError(f"白名单包含链接或特殊 Git 成员：{name}")
        key = receive_zip.path_key(name)
        if key in seen:
            raise ValueError(f"官方路径冲突：{name}")
        seen.add(key)
        found[name] = blob
        if len(found) >= package.MAX_FILES:
            raise ValueError("官方文档超出成员上限")
    if allowed.keys() - matched_paths:
        raise ValueError("固定提交缺少显式官方路径：" + ", ".join(sorted(allowed.keys() - matched_paths)))
    if not found:
        raise ValueError("路径与扩展名白名单未选中官方文档")
    return found


def index_member(commit):
    return f"official-index/{commit}.json.gz"


def original_member(commit, name):
    return f"official/{commit}/{name}"


def read_bounded(path, limit):
    path = intake_paths.absolute(path)
    if not path.is_file() or path.stat().st_size > limit:
        raise ValueError(f"需要大小范围内的普通文件：{path}")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"文件超出大小上限：{path}")
    return data


def git_blob(repository, blob):
    size = int(git(repository, "cat-file", "-s", blob))
    if size > MAX_FILE_BYTES:
        raise ValueError(f"官方文档 Git 对象超出大小上限：{blob}")
    return git(repository, "cat-file", "blob", blob)


def decode_blob(data, oid, algorithm, name):
    digest = hashlib.new(algorithm, b"blob " + str(len(data)).encode() + b"\0")
    digest.update(data)
    if digest.hexdigest() != oid:
        raise ValueError(f"文件与已固定 Git 对象不符：{name}")
    if b"\0" in data or data.startswith(b"version https://git-lfs.github.com/spec/v1") or SENSITIVE.search(data):
        raise ValueError(f"白名单成员包含二进制、LFS 指针或疑似凭据：{name}")
    return data.decode("utf-8-sig")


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
