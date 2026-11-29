"""Keep archived publication observations distinct from live release verification."""

import re
from datetime import date

from devkit.core.release_candidates import EVIDENCE_ERRORS, digest
from devkit.core.release_origin import object_id
from devkit.migrations import version_key


class ArtifactConflict(ValueError):
    pass


def historical_publications(directory):
    raw = directory.get("published_observations", [])
    if type(directory.get("schema")) is not int or directory["schema"] != 1 or not isinstance(raw, list):
        raise ValueError("历史发布登记格式无效")
    found = set()
    records = []
    for item in raw:
        if item["tag"] != "v" + item["version"] or item["tag"] in found or type(item["prerelease"]) is not bool:
            raise ValueError("历史发布标签或记录重复")
        version_key(item["version"])
        object_id(item["commit"])
        date.fromisoformat(item["observed"])
        if not all(re.fullmatch("[a-f0-9]{64}", value) for value in item.get("assets", {}).values()):
            raise ValueError("历史 Release 资产 SHA-256 无效")
        withdrawn = item.get("status") in {"withdrawn", "revoked"}
        records.append(
            {
                **item,
                "status": "unknown" if withdrawn else "stale",
                "reason": "历史发布已撤回" if withdrawn else "只有固定的历史发布观察，当前发布状态待核对",
            }
        )
        found.add(item["tag"])
    return records


def apply_history(origin, raw_releases, releases, history):
    by_tag = {item["tag"]: item for item in history}
    asset_lists = {item.get("id"): item.get("assets", []) for item in raw_releases if item.get("id") is not None}
    for current in releases:
        historical = by_tag.get(current["tag"])
        if not historical or current["status"] != "verified":
            continue
        try:
            verify_history(origin, current, historical, asset_lists)
        except EVIDENCE_ERRORS as exc:
            current.update(status="unknown", reason=f"Release 与历史登记冲突或不可核验：{exc}")


def verify_history(origin, current, historical, asset_lists):
    if (
        historical["commit"] != current["commit"]
        or historical["prerelease"] is not current["prerelease"]
        or ("release_id" in historical and historical["release_id"] != current["release_id"])
    ):
        raise ValueError("发布标签、渠道或 Release ID 已变化")
    if historical["status"] != "stale":
        raise ValueError(historical["reason"])
    assets = historical.get("assets", {})
    verify_assets(origin, current, assets, asset_lists)
    if current["verified_scope"] == "wheel" and required_assets(current).issubset(assets):
        current["verified_scope"] = "recorded_release"


def verify_assets(origin, current, expected_assets, asset_lists):
    wheel = current["value"]
    for name, expected in expected_assets.items():
        if name == wheel["name"]:
            actual = wheel["sha256"]
        else:
            matching = [asset for asset in asset_lists.get(current["release_id"], []) if asset.get("name") == name]
            if len(matching) != 1:
                raise ValueError(f"历史 Release 资产缺失或重复：{name}")
            actual = digest(origin.asset(matching[0]))
        if actual != expected:
            raise ArtifactConflict(f"Release 资产摘要已变化：{name}")


def active_candidates(entries):
    replaced = {old for item in entries if item["status"] == "verified" for old in item["record"]["supersedes"]}
    return [
        item
        for item in entries
        if not replaced.intersection(item["record"].get(key) for key in ("version", "commit", "sha256"))
    ]


def conflicting_versions(entries):
    seen = set()
    for item in entries:
        if item["record"]["status"] == "accepted":
            version = version_key(item["record"]["version"])
            if version in seen:
                return True
            seen.add(version)
    return False


def apply_registry(origin, raw_releases, releases, registry, history):
    active = active_candidates(registry.get("value", []))
    ambiguous = conflicting_versions(active)
    invalid = next((item for item in active if item["registration"] not in {"verified", "withdrawn"}), None)
    unreadable = next((state for state in (registry, history) if state["status"] != "verified"), None)
    asset_lists = {item.get("id"): item.get("assets", []) for item in raw_releases if item.get("id") is not None}
    for current in releases:
        if current["status"] != "verified":
            continue
        signed = None
        try:
            if unreadable or invalid:
                fact = unreadable or invalid
                raise ValueError(f"版本或批准登记不可核对：{fact.get('reason', '未知')}")
            if ambiguous:
                raise ValueError("Release 与同版本的多个签收登记冲突")
            matching = [item for item in active if item["record"]["tag"] == current["tag"]]
            if not matching:
                continue
            if len(matching) != 1 or matching[0]["status"] != "verified":
                raise ValueError("Release 与候选登记冲突、撤回或签收关系无法核对")
            signed = matching[0]
            if current["commit"] != signed["record"]["commit"]:
                raise ValueError("Release 标签与签收提交冲突")
            assets = signed["assets"]
            verify_assets(origin, current, assets, asset_lists)
            if not required_assets(current).issubset(assets):
                raise ValueError("固定签收归档缺少完整的四件发布制品")
            current["verified_scope"] = "signed_release"
        except EVIDENCE_ERRORS as exc:
            current.update(status="unknown", reason=str(exc))
            if signed and isinstance(exc, ArtifactConflict):
                signed.update(status="unknown", reason=str(exc))


def required_assets(current):
    return {f"devkit-{current['version']}.tar.gz", current["value"]["name"], "SHA256SUMS", "devkit.pyz"}
