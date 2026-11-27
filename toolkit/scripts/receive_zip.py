"""私有附件按内容归档。原件保留在输入位置，完成核对后由交付者整理。"""

import argparse
import hashlib
import json
import os
import shutil
import stat
import tempfile
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath

MAX_ENTRIES = 50000
MAX_BYTES = 1024**3


def path_key(name):
    return unicodedata.normalize("NFC", name).casefold()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def unpack(archive, target, *, legacy=False):
    members = {}
    paths = {}
    explicit = set()
    with zipfile.ZipFile(archive) as package:
        entries = package.infolist()
        if len(entries) > MAX_ENTRIES or sum(item.file_size for item in entries) > MAX_BYTES:
            raise ValueError("附件超过单次自动收件范围，请分包或人工核实")
        for item in entries:
            name = item.filename if legacy else item.orig_filename
            path = PurePosixPath(name)
            mode = stat.S_IFMT(item.external_attr >> 16)
            is_dir = item.is_dir()
            if (
                path.is_absolute()
                or ".." in path.parts
                or "\\" in name
                or ":" in name
                or not path.parts
                or mode not in (0, stat.S_IFDIR, stat.S_IFREG)
                or (
                    not legacy
                    and (
                        any(ord(c) < 32 or ord(c) == 127 for c in name)
                        or name != path.as_posix() + ("/" if is_dir else "")
                        or mode not in (0, stat.S_IFDIR if is_dir else stat.S_IFREG)
                        or (is_dir and item.file_size)
                    )
                )
            ):
                raise ValueError("不支持的压缩包路径或文件类型")
            for entry in (path, *list(path.parents)[:-1]):
                raw = entry.as_posix()
                key = raw if legacy else path_key(raw)
                value = (raw, is_dir or entry != path)
                if paths.setdefault(key, value) != value:
                    raise ValueError("压缩包成员路径冲突")
            if (path in explicit and not (legacy and is_dir)) or (not legacy and len(paths) > MAX_ENTRIES):
                raise ValueError("压缩包有重复成员或展开条目过多")
            explicit.add(path)
        target.mkdir(parents=True, exist_ok=True)
        for item in entries:
            path = PurePosixPath(item.filename)
            out = target.joinpath(*path.parts)
            if item.is_dir():
                out.mkdir(parents=True, exist_ok=True)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with package.open(item) as src, out.open("xb") as dest:
                shutil.copyfileobj(src, dest)
            members[path.as_posix()] = digest(out)
    return members


def receive(source, root):
    if source.is_symlink() or not source.is_file() or source.stat().st_size > MAX_BYTES:
        raise ValueError("需提交范围内的普通压缩包文件")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as temp:
        stage = Path(temp) / "package"
        stage.mkdir(mode=0o700)
        raw = stage / "original.zip"
        shutil.copyfile(source, raw)
        fingerprint = digest(raw)
        target = root / fingerprint
        members = unpack(raw, stage / "files")
        receipt = {"sha256": fingerprint, "files": members}
        (stage / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n")
        try:
            os.rename(stage, target)
        except OSError as error:
            if not target.is_dir() or target.is_symlink():
                raise
            for p in stage.rglob("*"):
                other = target / p.relative_to(stage)
                if (
                    other.is_symlink()
                    or (p.is_dir() and not other.is_dir())
                    or (p.is_file() and (not other.is_file() or digest(p) != digest(other)))
                ):
                    raise ValueError("已有归档内容不一致，请核实") from error
            if {p.relative_to(stage) for p in stage.rglob("*")} != {p.relative_to(target) for p in target.rglob("*")}:
                raise ValueError("已有归档目录清单不一致") from error
        return target


def verify_legacy(target):
    if target.is_symlink() or not target.is_dir():
        raise ValueError("遗留归档必须是普通目录")
    for entry in target.rglob("*"):
        if entry.is_symlink() or not (entry.is_dir() or entry.is_file()):
            raise ValueError("遗留归档包含链接或特殊文件")
    receipt = json.loads((target / "receipt.json").read_text())
    raw = target / "original.zip"
    if target.name != receipt["sha256"] or raw.stat().st_size > MAX_BYTES or digest(raw) != target.name:
        raise ValueError("遗留归档原始数据摘要不符")
    with tempfile.TemporaryDirectory() as temp:
        files = target / "files"
        expected = Path(temp) / "files"
        if unpack(raw, expected, legacy=True) != receipt["files"]:
            raise ValueError("遗留归档成员清单不符")
        if {p.relative_to(expected) for p in expected.rglob("*") if p.is_dir()} != {
            p.relative_to(files) for p in files.rglob("*") if p.is_dir()
        }:
            raise ValueError("遗留归档目录清单不符")
    actual = {p.relative_to(files).as_posix(): digest(p) for p in files.rglob("*") if p.is_file()}
    if actual != receipt["files"]:
        raise ValueError("遗留归档成员摘要不符")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        print(receive(args.source, args.archive))
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as error:
        parser.exit(1, f"收件失败：{error}\n")


if __name__ == "__main__":
    main()
