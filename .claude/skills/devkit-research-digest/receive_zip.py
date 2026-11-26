"""私有附件按内容归档。原件保留在输入位置，完成核对后由交付者整理。"""

import argparse
import hashlib
import json
import os
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def unpack(archive, target):
    members = {}
    with zipfile.ZipFile(archive) as package:
        entries = package.infolist()
        if len(entries) > 50000 or sum(item.file_size for item in entries) > 1024**3:
            raise ValueError("附件超过单次自动收件范围，请分包或人工核实")
        for item in entries:
            name = item.filename
            path = PurePosixPath(name)
            mode = stat.S_IFMT(item.external_attr >> 16)
            if (
                path.is_absolute()
                or ".." in path.parts
                or "\\" in name
                or ":" in name
                or not path.parts
                or mode not in (0, stat.S_IFREG, stat.S_IFDIR)
            ):
                raise ValueError("不支持的压缩包路径或文件类型")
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        print(receive(args.source, args.archive))
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as error:
        parser.exit(1, f"收件失败：{error}\n")
