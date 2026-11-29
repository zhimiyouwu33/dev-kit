"""Verify the registered Kit product and read back its published bytes from GitHub."""

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = "zhimiyouwu33/workflow-kit"
REGISTRY = "docs/handoff/versions.json"


def git(*args):
    return subprocess.check_output(["git", *args])


def oid(value):
    if not re.fullmatch("[0-9a-f]{40}", value):
        raise ValueError("需要固定的完整 Git 提交")
    return value


def registry(revision):
    fixed = oid(git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip())
    return json.loads(git("show", f"{fixed}:{REGISTRY}"))


def check_history(base, current):
    # Only the introduction of this registry may have no predecessor file.
    git("merge-base", "--is-ancestor", oid(base), oid(current))
    if not git("ls-tree", base, "--", REGISTRY):
        return
    before, after = registry(base), registry(current)
    for old in before.get("published_observations", []):
        matches = [r for r in after.get("published_observations", []) if r.get("tag") == old["tag"]]
        if len(matches) != 1 or any(
            matches[0].get(k) != old[k] for k in ("commit", "assets", "release_id") if k in old
        ):
            raise ValueError(f"历史发布身份被移动或移除：{old['tag']}")
    for old in before["candidates"]:
        matches = [r for r in after["candidates"] if r.get("sha256") == old["sha256"]]
        identity = ("version", "commit", "tree", "artifact_commit", "archive", "archive_sha256", "wheel", "tag")
        if len(matches) != 1 or any(matches[0].get(k) != old.get(k) for k in identity):
            raise ValueError("已有候选身份必须保留；修补另登后继")
        if old.get("publication") == "published":
            if matches[0].get("publication") != "published":
                raise ValueError("已发布的事实须保留；撤回使用独立采用状态")
            for new in after["candidates"]:
                if new["version"] == old["version"] and new["sha256"] != old["sha256"] and new["status"] == "accepted":
                    raise ValueError("已发布版本的修补需要后继版本号")


def version_record(version, product, revision):
    if not re.fullmatch(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)(?:(?:a|b|rc)(?:0|[1-9]\d*))?", version):
        raise ValueError("请输入规范化的稳定或预发行版本")
    parent = oid(git("rev-parse", "--verify", "--end-of-options", revision + "^{commit}").decode().strip())
    data = registry(parent)
    rows = [r for r in data["candidates"] if r["version"] == version and r["status"] == "accepted"]
    if data["schema"] != 1 or len(rows) != 1 or rows[0]["commit"] != oid(product):
        raise ValueError("需要唯一已签收的版本和一致的产品提交")
    row = rows[0]
    if row["tag"] != "v" + version or git("rev-parse", product + "^{tree}").decode().strip() != row["tree"]:
        raise ValueError("标签名或产品树与登记冲突")
    for key in ("commit", "artifact_commit", "approval_commit", "integrated"):
        git("merge-base", "--is-ancestor", oid(row[key]), parent)
    git("merge-base", "--is-ancestor", product, row["integrated"])
    git("diff", "--exit-code", product, row["integrated"], "--", "src", "pyproject.toml", "uv.lock")
    if not git("show", row["approval_commit"] + ":" + row["approval"]).strip():
        raise ValueError("签收依据为空")
    version_file = git("show", product + ":src/devkit/__init__.py").decode()
    if re.findall(r'^__version__ = "([^"]+)"$', version_file, re.MULTILINE) != [version]:
        raise ValueError("源码版本与批准版本不同")
    return row


def approved_files(row):
    payload = git("show", row["artifact_commit"] + ":" + row["archive"])
    if hashlib.sha256(payload).hexdigest() != row["archive_sha256"]:
        raise ValueError("签收归档摘要不符")
    wheel = f"devkit-{row['version']}-py3-none-any.whl"
    names = {wheel, f"devkit-{row['version']}.tar.gz", "devkit.pyz", "SHA256SUMS"}
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        if sorted(archive.namelist()) != sorted(names) or row["wheel"] != wheel:
            raise ValueError("附件与登记不一致")
        files = {name: archive.read(name) for name in names}
    hashes = {name: hashlib.sha256(body).hexdigest() for name, body in files.items()}
    lines = [f"{hashes[name]}  {name}" for name in names - {"SHA256SUMS"}]
    if hashes[wheel] != row["sha256"] or sorted(files["SHA256SUMS"].decode().splitlines()) != sorted(lines):
        raise ValueError("制品清单或 wheel 与批准摘要不同")
    return files


def readback(row, files, notes):
    tag = row["tag"]
    remote = json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/releases/tags/{tag}"]))
    target = subprocess.check_output(["gh", "api", f"repos/{REPO}/commits/{tag}", "--jq", ".sha"], text=True).strip()
    prerelease = not row["version"].split(".")[-1].isdigit()
    if (
        target != row["commit"]
        or remote["draft"] is not False
        or remote["prerelease"] is not prerelease
        or not remote["published_at"]
        or remote["tag_name"] != tag
        or remote["body"].strip() != notes.read_text().strip()
        or sorted(a["name"] for a in remote["assets"]) != sorted(files)
    ):
        raise ValueError("远端标签、可见状态、发布说明或附件与批准计划不同")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["gh", "release", "download", tag, "--repo", REPO, "--dir", tmp], check=True)
        if any((Path(tmp) / name).read_bytes() != body for name, body in files.items()):
            raise ValueError("回下载与签收制品不同")
    return remote["html_url"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", nargs="?")
    parser.add_argument("product", nargs="?")
    parser.add_argument("--compare-base", help="核对已有候选和发布身份的不可变字段")
    parser.add_argument("--registry-ref", default="HEAD")
    parser.add_argument("--export", type=Path, help="将已签收制品写到全新目录")
    parser.add_argument("--readback-notes", type=Path, help="按批准说明回读已发布 Release")
    args = parser.parse_args()
    if args.compare_base:
        current = git("rev-parse", "--verify", "--end-of-options", args.registry_ref + "^{commit}").decode().strip()
        check_history(args.compare_base, current)
        print("登记身份检查通过")
        if args.version is None and args.product is None:
            return
    if not args.version or not args.product:
        parser.error("需要版本和完整产品提交")
    row = version_record(args.version, args.product, args.registry_ref)
    files = approved_files(row)
    if args.export:
        args.export.mkdir()
        for name, body in files.items():
            (args.export / name).write_bytes(body)
    if args.readback_notes:
        print(readback(row, files, args.readback_notes))
    print(f"{row['tag']} {row['commit']} wheel sha256 {row['sha256']}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        sys.exit(f"发布核对受阻：{exc}")
