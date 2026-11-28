"""Portable upstream asset format 1. Only explicitly listed files leave the authoring directory."""

import hashlib
import json
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from devkit.runtime import intake_paths, receive_zip

MAX_FILES = 4096
MAX_BYTES = 128 * 1024**2
MAX_MANIFEST = 2 * 1024**2
IDENT = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
SHA = re.compile(r"[0-9a-f]{64}")
FIELDS = {"format", "id", "upstream", "versions", "parents", "license", "sharing", "omitted", "maintainer", "files"}


def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def pairs(items):
    obj = dict(items)
    if len(obj) != len(items):
        raise ValueError("清单字段重复")
    return obj


def load(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_MANIFEST:
        raise ValueError("资产清单缺失或过大")
    return json.loads(path.read_bytes(), object_pairs_hook=pairs)


def file_name(name):
    path = PurePosixPath(name)
    if (
        not path.parts
        or name != path.as_posix()
        or path.is_absolute()
        or any(part.startswith(".") or part.endswith((" ", ".")) for part in path.parts)
        or any(ord(c) < 32 or ord(c) == 127 or c in '\\:<>"|?*' for c in name)
        or any(re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", part) for part in path.parts)
    ):
        raise ValueError("资产成员路径无效")
    return name


def validate(spec, *, author=False):
    if not isinstance(spec, dict) or set(spec) != FIELDS or type(spec["format"]) is not int or spec["format"] != 1:
        raise ValueError("不支持的资产清单格式或字段")
    if not IDENT.fullmatch(spec["id"]) or spec["sharing"] != "shareable":
        raise ValueError("身份或共享许可无效")
    if not all(isinstance(spec[k], str) and spec[k].strip() for k in ("upstream", "maintainer", "license", "omitted")):
        raise ValueError("缺少出处、维护人、许可或未包含范围")
    versions = spec["versions"]
    if (
        not isinstance(versions, dict)
        or not versions
        or not all(
            k.strip() and isinstance(v, str) and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", v)
            for k, v in versions.items()
        )
    ):
        raise ValueError("每个版本需要固定来源标识")
    parents = spec["parents"]
    if not isinstance(parents, list) or len(set(parents)) != len(parents) or not all(SHA.fullmatch(p) for p in parents):
        raise ValueError("父修订无效")
    files = spec["files"]
    if not isinstance(files, (list, dict) if author else dict) or not 0 < len(files) <= MAX_FILES:
        raise ValueError("请明确列出可移交成员")
    if isinstance(files, dict) and not all(SHA.fullmatch(v) for v in files.values()):
        raise ValueError("成员摘要无效")
    seen = set()
    for name in files:
        key = receive_zip.path_key(file_name(name))
        if key in seen:
            raise ValueError("资产成员重复")
        seen.add(key)


def revision(spec):
    return hashlib.sha256(encoded(spec)).hexdigest()


def inspect(archive, folder):
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size > MAX_BYTES:
        raise ValueError("资产包必须是范围内的普通文件")
    with zipfile.ZipFile(archive) as z:
        entries = z.infolist()
        if len(entries) > MAX_FILES + 1 or sum(e.file_size for e in entries) > MAX_BYTES:
            raise ValueError("资产包超出成员或字节上限")
        for entry in entries:
            if entry.is_dir() or (entry.filename != "asset.json" and not entry.filename.startswith("files/")):
                raise ValueError("资产包包含未声明的路径")
    actual = receive_zip.unpack(archive, folder)
    spec = load(folder / "asset.json")
    validate(spec)
    del actual["asset.json"]
    if actual != {"files/" + n: h for n, h in spec["files"].items()}:
        raise ValueError("资产成员或完整性与清单不符")
    return spec


def member(z, name, data):
    info = zipfile.ZipInfo(name)
    info.create_system = 3
    info.external_attr = 0o100644 << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    with z.open(info, "w") as dest:
        if isinstance(data, bytes):
            dest.write(data)
        else:
            shutil.copyfileobj(data, dest)


def pack(descriptor, output, parents=None):
    descriptor = intake_paths.absolute(descriptor)
    output = intake_paths.absolute(output)
    spec = load(descriptor)
    if parents is not None:
        spec["parents"] = parents
    validate(spec, author=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp)
        archive = stage / "export.zip"
        hashes = {}
        size = 0
        with zipfile.ZipFile(archive, "w") as z:
            for name in sorted(spec["files"]):
                path = intake_paths.absolute(descriptor.parent / "files" / name)
                if not path.is_file():
                    raise ValueError("缺少普通资产成员：" + name)
                size += path.stat().st_size
                if size > MAX_BYTES:
                    raise ValueError("资产超过字节上限")
                with path.open("rb") as src:
                    member(z, "files/" + name, src)
                hashes[name] = receive_zip.digest(path)
            spec["files"] = hashes
            member(z, "asset.json", encoded(spec))
        inspect(archive, stage / "check")
        sha = receive_zip.digest(archive)
        try:
            os.link(archive, output)
        except FileExistsError:
            if not output.is_file() or receive_zip.digest(output) != sha:
                raise ValueError("输出已存在且与导出内容不同") from None
    return {"id": spec["id"], "revision": revision(spec), "sha256": sha, "file": str(output)}
