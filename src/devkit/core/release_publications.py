"""Resolve published release records, tags and downloadable wheels."""

import re
from collections import Counter

from devkit.core.release_candidates import PRE_VERSION, RELEASE_VERSION, WHEEL, digest, observation, verify_wheel
from devkit.core.release_origin import EvidenceMissing, EvidenceUnavailable, version_at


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
