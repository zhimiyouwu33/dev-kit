"""Verify the registered Kit product and read back its published bytes from GitHub."""

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

# This maintainer command runs from the source checkout, including before uv sync.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from devkit.core.release_history import check_published_identity  # noqa: E402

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
    before = registry(base) if git("ls-tree", base, "--", REGISTRY) else {"candidates": []}
    after = registry(current)
    for old in before.get("published_observations", []):
        matches = [r for r in after.get("published_observations", []) if r.get("tag") == old["tag"]]
        if len(matches) != 1 or any(
            matches[0].get(k) != old[k] for k in ("commit", "assets", "release_id") if k in old
        ):
            raise ValueError(f"历史发布身份被移动或移除：{old['tag']}")
    for observed in after.get("published_observations", []):
        for candidate in after["candidates"]:
            if candidate["status"] != "accepted" or candidate["version"] != observed["version"]:
                continue
            check_registered_assets(candidate, observed)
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
    signed = git("show", row["approval_commit"] + ":" + row["approval"])
    if product.encode() not in signed or row["sha256"].encode() not in signed:
        raise ValueError("签收依据未绑定固定提交和 wheel 摘要")
    version_file = git("show", product + ":src/devkit/__init__.py").decode()
    if re.findall(r'^__version__ = "([^"]+)"$', version_file, re.MULTILINE) != [version]:
        raise ValueError("源码版本与批准版本不同")
    for observed in data.get("published_observations", []):
        if observed["version"] == version:
            check_registered_assets(row, observed)
    return row


def check_registered_assets(row, historical):
    digests = {name: hashlib.sha256(body).hexdigest() for name, body in approved_files(row).items()}
    check_published_identity(row, digests, historical)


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


def api(path, *, raw=False):
    headers = ["-H", "Accept: application/octet-stream"] if raw else []
    result = subprocess.check_output(["gh", "api", "--hostname", "github.com", *headers, f"repos/{REPO}/{path}"])
    return result if raw else json.loads(result)


def remote_tag(tag):
    ref = api(f"git/ref/tags/{tag}")
    if ref["ref"] != f"refs/tags/{tag}":
        raise ValueError("远端引用不是指定标签")
    obj = ref["object"]
    for _ in range(8):
        pin = oid(obj["sha"])
        if obj["type"] == "commit":
            return pin
        if obj["type"] != "tag":
            break
        obj = api(f"git/tags/{pin}")["object"]
    raise ValueError("远端标签无法解引用到一个提交")


def readback(row, files, notes, release_id=None, *, draft=False):
    tag = row["tag"]
    if remote_tag(tag) != row["commit"]:
        raise ValueError("远端标签与固定源码不同")
    remote = api(f"releases/{release_id}" if release_id else f"releases/tags/{tag}")
    prerelease = not row["version"].split(".")[-1].isdigit()
    if (
        (release_id is not None and remote["id"] != release_id)
        or remote["draft"] is not draft
        or remote["prerelease"] is not prerelease
        or (not draft and not remote["published_at"])
        or remote["tag_name"] != tag
        or remote["body"].strip() != notes.read_text().strip()
        or sorted(a["name"] for a in remote["assets"]) != sorted(files)
    ):
        raise ValueError("远端标签、可见状态、发布说明或附件与批准计划不同")
    for asset in remote["assets"]:
        if (
            type(asset["id"]) is not int
            or asset["id"] <= 0
            or asset["state"] != "uploaded"
            or api(f"releases/assets/{asset['id']}", raw=True) != files[asset["name"]]
        ):
            raise ValueError("回下载与签收制品不同")
    if remote_tag(tag) != row["commit"]:
        raise ValueError("读取期间标签发生变化")
    return remote["html_url"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", nargs="?")
    parser.add_argument("product", nargs="?")
    parser.add_argument("--compare-base", help="核对已有候选和发布身份的不可变字段")
    parser.add_argument("--registry-ref", default="HEAD")
    parser.add_argument("--export", type=Path, help="将已签收制品写到全新目录")
    parser.add_argument("--readback-notes", type=Path, help="按批准说明回读已发布 Release")
    parser.add_argument("--release-id", type=int, help="本次不可变的 GitHub Release ID")
    parser.add_argument("--draft", action="store_true", help="只核对指定 ID 的草稿")
    parser.add_argument("--check-remote-tag", action="store_true")
    args = parser.parse_args()
    if args.draft and not (args.readback_notes and args.release_id):
        parser.error("草稿回读需要 ID 及批准说明")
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
    if args.check_remote_tag and remote_tag(row["tag"]) != row["commit"]:
        raise ValueError("远端标签与签收产品不同")
    if args.readback_notes:
        print(readback(row, files, args.readback_notes, args.release_id, draft=args.draft))
    print(f"{row['tag']} {row['commit']} wheel sha256 {row['sha256']}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, TypeError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        sys.exit(f"发布核对受阻：{exc}")
