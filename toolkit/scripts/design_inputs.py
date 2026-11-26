"""读取固定 Git 对象并检查设计资料的相对引用。"""

import os
import posixpath
import re
import subprocess
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit


def git(root, *args):
    r = subprocess.run(["git", "--literal-pathspecs", *args], cwd=root, capture_output=True)
    if r.returncode:
        raise ValueError(f"无法读取固定设计输入 {args[-1]}")
    return r.stdout


def path_name(value):
    if not isinstance(value, str) or not value or value == ".":
        raise ValueError("设计路径必须是仓库内的相对路径")
    p = PurePosixPath(value)
    if p.is_absolute() or value != str(p) or any(x in {".git", ".."} for x in p.parts) or "\\" in value:
        raise ValueError(f"无效设计路径 {value}")
    return value


def content(root, revision, path):
    return git(root, "show", f"{revision}:{path_name(path)}").decode()


def inventory(root, revision):
    rows = git(root, "ls-tree", "-rz", revision)
    files = {}
    for row in rows.split(b"\0"):
        if row:
            meta, name = row.split(b"\t", 1)
            mode, _, oid = meta.decode().split()
            files[os.fsdecode(name)] = (mode, oid)
    return files


def strings(value, field, *, empty=False):
    if (
        not isinstance(value, list)
        or (not value and not empty)
        or not all(isinstance(s, str) and s.strip() for s in value)
    ):
        raise ValueError(f"{field} 需要有效列表")
    return value


def meaningful(text, path):
    body = [
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith(("#", "%%", "- 状态："))
    ]
    if not body or re.search(r"\{\{[^}]+\}\}|^\s*(?:TODO|TBD|待填写)\s*$|草稿 / 已确认", text, re.M):
        raise ValueError(f"设计文件为空或残留占位：{path}")


def linked_inputs(root, revision, path):
    """固定实际 Markdown 相对链接指向的文件，忽略代码示例、外部链接与页内锚点。"""
    if not path.endswith(".md"):
        return set()
    source = re.sub(r"^\s*(```|~~~).*?^\s*\1[^\n]*$", "", content(root, revision, path), flags=re.M | re.S)
    result = set()
    for match in re.finditer(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))", source):
        dest = urlsplit(match.group(1) or match.group(2))
        if dest.scheme or dest.netloc or not dest.path:
            continue
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(dest.path)))
        result.add(path_name(resolved))
    return result
