"""Validate registered candidate evidence and match downloadable GitHub Releases to it."""

import hashlib
import io
import json
import re
import subprocess
import zipfile
from collections import Counter
from datetime import date
from email.parser import BytesParser
from pathlib import PurePosixPath

from devkit.core.release_origin import (
    MAX_ARTIFACT,
    EvidenceMissing,
    EvidenceUnavailable,
    object_id,
    version_at,
)
from devkit.core.update_source import verify_wheel_files
from devkit.migrations import version_key

EVIDENCE_ERRORS = (
    OSError,
    ValueError,
    KeyError,
    TypeError,
    AttributeError,
    zipfile.BadZipFile,
    RuntimeError,
    subprocess.SubprocessError,
)
RELEASE_VERSION = r"\d+\.\d+\.\d+"
PRE_VERSION = RELEASE_VERSION + r"(?:a|b|rc)\d+"
WHEEL = "devkit-{}-py3-none-any.whl"


def observation(read, **details):
    try:
        return {"status": "verified", "value": read(), **details}
    except EVIDENCE_ERRORS as exc:
        status = "missing" if isinstance(exc, EvidenceMissing) else "unknown"
        return {"status": status, "reason": str(exc), **details}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_manifest_wheel(contents, name, sha256):
    entries = {}
    for line in contents.decode("ascii").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64}) [ *]([^/\\]+)", line)
        if not match or match[2] in entries:
            raise ValueError("发布 SHA256SUMS 格式无效或条目重复")
        entries[match[2]] = match[1]
    if entries.get(name) != sha256:
        raise ValueError("发布 SHA256SUMS 中 wheel 条目缺失或摘要不符")


def archive_member(archive, name):
    matches = [m for m in archive.infolist() if m.filename == name]
    if len(matches) != 1 or not 0 < matches[0].file_size <= MAX_ARTIFACT:
        raise ValueError(f"归档成员缺失、重复或大小无效：{name}")
    return archive.read(matches[0])


def verify_wheel(origin, pin, data, version):
    if len(data) > MAX_ARTIFACT:
        raise ValueError("wheel 超出核验大小限制")
    with zipfile.ZipFile(io.BytesIO(data)) as wheel:
        if sum(member.file_size for member in wheel.infolist()) > MAX_ARTIFACT:
            raise ValueError("wheel 展开大小超出核验限制")
        meta = archive_member(wheel, f"devkit-{version}.dist-info/METADATA")
        fields = BytesParser().parsebytes(meta)
        if fields.get_all("Name") != ["devkit"] or fields.get_all("Version") != [version]:
            raise ValueError("wheel 名称或版本与登记不同")
        verify_wheel_files(wheel, origin.files(pin), pin)


def checked_record(record, origin, head):
    version = record["version"]
    version_key(version)
    if not re.fullmatch(rf"{RELEASE_VERSION}|{PRE_VERSION}", version):
        raise ValueError("候选版本格式无效")
    if record["tag"] != "v" + version or record["wheel"] != WHEEL.format(version):
        raise ValueError("候选标签或 wheel 文件名与版本不符")
    if not re.fullmatch("[a-f0-9]{64}", record["sha256"]):
        raise ValueError("候选 wheel 需要 SHA-256")
    date.fromisoformat(record["observed"])
    if not isinstance(record["supersedes"], list) or not all(isinstance(v, str) for v in record["supersedes"]):
        raise ValueError("候选替换关系无效")
    limitations = record["limitations"]
    if not isinstance(limitations, str) and (
        not isinstance(limitations, list) or not all(isinstance(item, str) for item in limitations)
    ):
        raise ValueError("候选限制无效")
    for field, suffix in (("approval", ".md"), ("archive", ".zip"), ("receipt", ".json")):
        if field == "receipt" and field not in record:
            continue
        path = PurePosixPath(record[field])
        if path.suffix != suffix or path.parts[:1] != ("docs",) or ".." in path.parts or str(path) != record[field]:
            raise ValueError(f"候选 {field} 路径无效")
    product = object_id(record["commit"])
    artifact = object_id(record["artifact_commit"])
    if origin.tree(product) != object_id(record["tree"]) or version_at(origin, product) != version:
        raise ValueError("候选产品树或版本与登记不同")
    origin.ancestor(product, artifact)
    integrated = record.get("integrated")
    if integrated:
        integrated = object_id(integrated)
        origin.ancestor(product, integrated)
        origin.ancestor(artifact, integrated)
        origin.ancestor(integrated, head)
        if origin.files(product) != origin.files(integrated):
            raise ValueError("集成提交的 Kit 包源码与签收产品不同")
    approval = object_id(record.get("approval_commit", artifact))
    origin.ancestor(artifact, approval)
    signed = origin.blob(approval, record["approval"])
    if product.encode() not in signed or record["sha256"].encode() not in signed:
        raise ValueError("签收回执未绑定产品提交和 wheel 摘要")
    raw = origin.blob(artifact, record["archive"])
    if len(raw) > MAX_ARTIFACT:
        raise ValueError("候选归档超出核验大小限制")
    archive_sha = digest(raw)
    if "archive_sha256" in record and record["archive_sha256"] != archive_sha:
        raise ValueError("候选归档摘要与登记不同")
    assets = {record["wheel"]: record["sha256"]}
    if "receipt" in record:
        receipt = json.loads(origin.blob(artifact, record["receipt"]))
        if (
            receipt["version"] != version
            or receipt["remote_product"] != product
            or receipt["product_tree"] != record["tree"]
            or receipt["archives"][PurePosixPath(record["archive"]).name] != archive_sha
            or receipt["artifacts"][record["wheel"]] != record["sha256"]
        ):
            raise ValueError("固定制品回执与候选登记不同")
        assets = receipt["artifacts"]
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if "receipt" not in record:
            extras = {f"devkit-{version}.tar.gz", "devkit.pyz", "SHA256SUMS"}
            assets.update(
                {name: digest(archive_member(archive, name)) for name in extras.intersection(archive.namelist())}
            )
        for name, expected in assets.items():
            if digest(archive_member(archive, name)) != expected:
                raise ValueError(f"候选归档成员摘要与登记不同：{name}")
        if "SHA256SUMS" in assets:
            verify_manifest_wheel(archive_member(archive, "SHA256SUMS"), record["wheel"], record["sha256"])
        data = archive_member(archive, record["wheel"])
    verify_wheel(origin, product, data, version)
    return assets


def candidates(origin, head, data, tags, releases):
    if type(data.get("schema")) is not int or data["schema"] != 1 or not isinstance(data.get("candidates"), list):
        raise ValueError("候选登记格式无效")
    rows = data["candidates"]
    for item in rows:
        if not isinstance(item, dict) or item.get("status") not in {
            "accepted",
            "withdrawn",
            "revoked",
            "superseded",
            "rejected",
            "pending",
        }:
            raise ValueError("候选登记包含无效记录")
        version = item["version"]
        if not re.fullmatch(rf"{RELEASE_VERSION}|{PRE_VERSION}", version) or item.get("tag") != "v" + version:
            raise ValueError("候选登记的版本或标签无效")
    return [
        candidate_state(record, origin, head, tags, releases)
        for record in rows
        if record["status"] in {"accepted", "withdrawn", "revoked"}
    ]


def candidate_state(record, origin, head, tags, releases):
    if record["status"] != "accepted":
        return {"record": record, "status": "unknown", "reason": "签收登记已撤回", "registration": "withdrawn"}
    state = observation(lambda: checked_record(record, origin, head), record=record)
    assets = state.pop("value", None)
    state["registration"] = state["status"]
    if assets is None:
        return state
    state["assets"] = assets
    tag = record["tag"]
    try:
        if tags is not None and tag in tags and origin.peel(tag, tags[tag]) != record["commit"]:
            raise ValueError("现有标签与签收提交冲突")
        published_wheels = [
            release["wheel_sha256"] for release in releases if release["tag"] == tag and "wheel_sha256" in release
        ]
        if set(published_wheels) - {record["sha256"]}:
            raise ValueError("同名 Release wheel 摘要与签收制品冲突")
    except EVIDENCE_ERRORS as exc:
        state.update(status="unknown", reason=str(exc))
    return state


def published(release):
    return release.get("draft") is False and bool(release.get("published_at"))


def release_wheel(origin, release, pin, version, entry):
    assets = [item for item in release.get("assets", []) if item.get("name") == WHEEL.format(version)]
    if len(assets) != 1:
        raise EvidenceMissing("已发布 Release 缺少唯一的 Kit wheel")
    data = origin.asset(assets[0])
    sha = digest(data)
    entry["wheel_sha256"] = sha
    if assets[0].get("digest") and assets[0]["digest"] != "sha256:" + sha:
        raise ValueError("Release wheel 实际摘要与资产登记不同")
    verify_wheel(origin, pin, data, version)
    return {"name": assets[0]["name"], "sha256": sha, "asset_id": assets[0]["id"]}


def release_targets(origin, releases, tags):
    targets = []
    names = Counter(release.get("tag_name") for release in releases if published(release))
    for release in releases:
        tag = release.get("tag_name") or ""
        version = tag.removeprefix("v")
        pattern = PRE_VERSION if release.get("prerelease") is True else RELEASE_VERSION
        entry = {
            "tag": tag,
            "draft": release.get("draft"),
            "published": published(release),
            "published_at": release.get("published_at"),
            "prerelease": release.get("prerelease"),
            "url": release.get("html_url"),
            "release_id": release.get("id"),
        }
        targets.append(entry)
        if not (
            entry["published"]
            and tag.startswith("v")
            and re.fullmatch(pattern, version)
            and isinstance(release.get("prerelease"), bool)
        ):
            entry.update(status="ineligible", reason="需要已公开发布且版本、渠道一致的 Release")
            continue
        entry["version"] = version

        def read(tag=tag, version=version, release=release, entry=entry):
            if names[tag] != 1:
                raise ValueError("同名已发布 Release 冲突")
            if tag not in tags:
                raise EvidenceUnavailable("已发布 Release 缺少 Git 标签")
            pin = origin.peel(tag, tags[tag])
            if version_at(origin, pin) != version:
                raise ValueError("Git 标签指向的 Kit 版本与 Release 不符")
            entry["commit"] = pin
            return release_wheel(origin, release, pin, version, entry)

        entry.update(observation(read))
        if entry["status"] == "verified":
            entry["verified_scope"] = "wheel"
    return targets
