"""Keep archived publication observations distinct from live release verification."""

import re
from datetime import date

from devkit.core.release_candidates import EVIDENCE_ERRORS, digest
from devkit.core.release_origin import object_id
from devkit.migrations import version_key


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
        records.append({**item, "status": "stale", "reason": "只有固定的历史发布观察，当前发布状态待核对"})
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
    wheel = current["value"]
    for name, expected in historical.get("assets", {}).items():
        if name == wheel["name"]:
            actual = wheel["sha256"]
        else:
            matching = [asset for asset in asset_lists.get(current["release_id"], []) if asset.get("name") == name]
            if len(matching) != 1:
                raise ValueError(f"历史 Release 资产缺失或重复：{name}")
            actual = digest(origin.asset(matching[0]))
        if actual != expected:
            raise ValueError(f"历史 Release 资产摘要已变化：{name}")
