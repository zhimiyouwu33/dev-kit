"""Verify fixed Git sources and read allowlisted official originals."""

import hashlib
import os
import re
import subprocess
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from devkit.core import asset_package as package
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
MAX_FILE_BYTES = 2 * 1024**2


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
