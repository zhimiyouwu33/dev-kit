"""Resolve version evidence and fixed targets for published and accepted update channels."""

import json
import shlex
from datetime import UTC, datetime
from pathlib import Path

from devkit.core.release_candidates import candidates, cross_check, observation, release_targets
from devkit.core.release_history import apply_history, historical_publications
from devkit.core.release_origin import REGISTRY, Github, Local, version_at
from devkit.core.update_source import OFFICIAL, Source
from devkit.migrations import version_key


def evidence(repository=None):
    origin = Local(repository) if repository else Github()
    head = observation(origin.head)
    tags = observation(origin.tags)
    releases = {"status": "unknown", "reason": "本地 Git 无法观察 GitHub Release"}
    if not repository:
        releases = observation(origin.releases)
    pin = head.get("value")
    if pin:
        head["version"] = observation(lambda: version_at(origin, pin))
    release_items = release_targets(origin, releases.get("value", []), tags.get("value", {}))
    registry = (
        observation(lambda: json.loads(origin.blob(pin, REGISTRY)))
        if pin
        else {
            "status": "unknown",
            "reason": "候选登记需要可核对的 Git 基点",
        }
    )
    history = registry
    accepted = registry
    if "value" in registry:
        directory = registry["value"]
        history = observation(lambda: historical_publications(directory))
        if "value" in history:
            apply_history(origin, releases.get("value", []), release_items, history["value"])
        accepted = observation(lambda: candidates(origin, pin, directory, tags.get("value"), release_items))
    cross_check(release_items, accepted)
    return {
        "origin": "local" if repository else "github",
        "repository": str(origin.root) if repository else OFFICIAL,
        "observed_at": datetime.now(UTC).isoformat(),
        "local_head": head if repository else {"status": "not_requested"},
        "remote_main": head if not repository else {"status": "unknown", "reason": "未联网"},
        "local_tags": tags if repository else {"status": "not_requested"},
        "remote_tags": tags if not repository else {"status": "unknown", "reason": "未联网"},
        "releases": {
            **{key: value for key, value in releases.items() if key != "value"},
            "items": release_items,
        },
        "candidates": accepted,
        "published_observations": history,
    }


def recommended(channel, upstream):
    if channel == "candidate":
        entries = [
            {**entry["record"], **{k: v for k, v in entry.items() if k != "record"}}
            for entry in upstream["candidates"].get("value", [])
            if isinstance(entry["record"].get("version"), str)
        ]
        superseded = {old for item in entries if item["status"] == "verified" for old in item["supersedes"]}
        entries = [
            item
            for item in entries
            if not superseded.intersection((item["version"], item.get("commit"), item.get("sha256")))
        ]
    else:
        entries = [
            item
            for item in upstream["releases"]["items"]
            if item.get("version") and item["prerelease"] is (channel == "prerelease")
        ]
        seen = {item["tag"] for item in entries}
        entries.extend(
            item
            for item in upstream["published_observations"].get("value", [])
            if item["prerelease"] is (channel == "prerelease") and item["tag"] not in seen
        )
    if not entries:
        return None
    try:
        target = max(entries, key=lambda item: version_key(item["version"]))
        if (
            channel == "candidate"
            and sum(version_key(item["version"]) == version_key(target["version"]) for item in entries) > 1
        ):
            return {**target, "status": "unknown", "reason": "存在同版本的多个签收登记，请按提交和摘要核对"}
        return target
    except ValueError:
        return None


def published_source(channel):
    upstream = evidence()
    target = recommended(channel, upstream)
    if not target or target["status"] != "verified":
        detail = target.get("reason") if target else "没有符合条件的已发布版本"
        raise ValueError(f"{channel} 来源未核实：{detail}")
    return Source("git", OFFICIAL, target["commit"])


def candidate_source(wheel, repository, saved):
    repository = repository or saved.get("repository")
    upstream = evidence(repository)
    if not repository and (
        upstream["remote_tags"]["status"] != "verified" or upstream["releases"]["status"] != "verified"
    ):
        raise ValueError("远端标签或 Release 状态未知，请核对访问权限，或明确指定本地 Kit 检出 --repository")
    if repository and upstream["local_tags"]["status"] != "verified":
        raise ValueError("本地 Git 标签不可读取，请核对 Git 对象库")
    target = recommended("candidate", upstream)
    if not target or target["status"] != "verified":
        detail = target.get("reason") if target else upstream["candidates"].get("reason", "没有已签收候选")
        raise ValueError(f"candidate 来源未核实：{detail}")
    previous = saved.get("source", {})
    if not wheel and previous.get("pin") == target["sha256"]:
        wheel = previous.get("url")
    if not wheel:
        raise ValueError(
            f"候选 {target['version']} 的 wheel SHA-256 {target['sha256']}；"
            f"请先从 {target['artifact_commit']}:{target['archive']} 获取并提供持久本地 --wheel"
        )
    path = Path(wheel).expanduser().resolve(strict=True)
    if path.name != target["wheel"]:
        raise ValueError(f"请提供登记的 wheel {target['wheel']}")
    git_url = Path(upstream["repository"]).as_uri() if repository else OFFICIAL
    source = Source("wheel", str(path), target["sha256"], git_url, target["commit"])
    source.spec()
    choice = {
        "channel": "candidate",
        "url": OFFICIAL,
        "source": source.record(),
        "evidence": {key: target.get(key) for key in ("version", "artifact_commit", "approval", "integrated")},
    }
    if repository:
        choice["repository"] = upstream["repository"]
    return choice, source


def observed_targets(running, installed, project_state, upstream):
    observed = {}
    for name in ("stable", "prerelease", "candidate"):
        target = recommended(name, upstream)
        if target is None:
            state = upstream["candidates"] if name == "candidate" else upstream["releases"]
            observed[name] = {"status": "unknown", "reason": state.get("reason", "没有符合条件的观察记录")}
            continue
        if name == "candidate":
            if upstream["origin"] == "github" and any(
                upstream[field]["status"] != "verified" for field in ("remote_tags", "releases")
            ):
                target = {**target, "status": "unknown", "reason": "无法核对远端标签或 Release 冲突"}
            if upstream["origin"] == "local" and upstream["local_tags"]["status"] != "verified":
                target = {**target, "status": "unknown", "reason": "无法核对本地 Git 标签"}
        observed[name] = comparison(target, running, installed.get("value"), project_state, upstream)
    return observed


def comparison(target, running, installed, project_state, upstream):
    result = dict(target)
    if target["status"] == "verified":
        result["cli_comparison"] = compare_program(running, target)
        if installed:
            result["path_cli_comparison"] = compare_program(installed, target)
    have = (project_state.get("value") or {}).get("template_version")
    if have:
        source = project_state["value"].get("template_source") or {}
        pin = (
            (target.get("sha256") or (target.get("value") or {}).get("sha256"))
            if source.get("kind") == "wheel"
            else target.get("commit")
        )
        known = bool(pin and source.get("pin") and (source.get("kind") == "wheel" or source.get("url") == OFFICIAL))
        result["template_comparison"] = version_comparison(
            have, target["version"], pin == source.get("pin") if known else None
        )
    if target["status"] == "verified" and target.get("archive"):
        repo = upstream["repository"]
        local = upstream["origin"] == "local"
        repository = f" --repository {shlex.quote(repo)}" if local else ""
        archive = f"{target['artifact_commit']}:{target['archive']}"
        result["acquire"] = {
            "path": target["archive"],
            "commit": target["artifact_commit"],
            "wheel": target["wheel"],
            "url": f"https://github.com/zhimiyouwu33/workflow-kit/blob/{target['artifact_commit']}/{target['archive']}",
            "local_object": f"git -C {shlex.quote(repo)} show {shlex.quote(archive)}" if local else None,
            "select": f"devkit update --channel candidate{repository} --wheel /绝对路径/{target['wheel']}",
        }
    elif target["status"] == "verified" and target.get("url"):
        result["acquire"] = {"url": target["url"], "wheel": target["value"]["name"]}
    return result


def compare_program(program, target):
    source = program.get("source")
    same = None
    if source:
        sha = target.get("sha256") or (target.get("value") or {}).get("sha256")
        if source["kind"] == "wheel":
            same = bool(sha and sha == source["pin"])
        else:
            same = not target.get("archive") and source["pin"] == target.get("commit") and source["url"] == OFFICIAL
    return version_comparison(program["version"], target["version"], same)


def version_comparison(have, want, same):
    try:
        difference = version_key(want) > version_key(have)
        if difference:
            return "newer"
        if version_key(want) < version_key(have):
            return "older"
        if same is None:
            return "same_version_source_unknown"
        return "same_source" if same else "same_version_different_source"
    except ValueError:
        return "unknown"
