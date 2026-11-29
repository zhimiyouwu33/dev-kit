"""Resolve version evidence and fixed targets for published and accepted update channels."""

import json
import shlex
from datetime import UTC, datetime
from pathlib import Path

from devkit.core.release_candidates import candidates, observation
from devkit.core.release_history import (
    active_candidates,
    apply_history,
    apply_registry,
    conflicting_versions,
    historical_publications,
)
from devkit.core.release_origin import REGISTRY, Github, Local, version_at
from devkit.core.release_publications import release_targets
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
        accepted = observation(lambda: candidates(origin, pin, directory, tags.get("value"), release_items))
    apply_registry(origin, releases.get("value", []), release_items, accepted, history)
    if "value" in history:
        apply_history(origin, releases.get("value", []), release_items, history["value"])
    return {
        "origin": "local" if repository else "github",
        "repository": str(origin.root) if repository else OFFICIAL,
        "observed_at": datetime.now(UTC).isoformat(),
        "publication_cache": {"status": "not_used"},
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
        active = active_candidates(upstream["candidates"].get("value", []))
        entries = [{**entry["record"], **{k: v for k, v in entry.items() if k != "record"}} for entry in active]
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
        if channel == "candidate" and conflicting_versions(active):
            return {**target, "status": "unknown", "reason": "存在同版本的多个签收登记，请按提交和摘要核对"}
        return target
    except ValueError:
        return None


def published_source(channel, wheel=None, saved=None, *, legacy=False):
    saved = saved or {}
    upstream = evidence()
    target = recommended(channel, upstream)
    if not target or target["status"] != "verified":
        detail = target.get("reason") if target else upstream["releases"].get("reason", "没有符合条件的已发布版本")
        raise ValueError(f"{channel} 来源未核实：{detail}")
    if reason := saved_publication_problem(channel, target, saved):
        raise ValueError(reason)
    artifact = target["value"]
    if legacy:
        return saved, Source("git", OFFICIAL, target["commit"])
    source = local_wheel(wheel, saved, artifact["name"], artifact["sha256"], OFFICIAL, target["commit"])
    choice = {
        "channel": channel,
        "url": OFFICIAL,
        "source": source.record(),
        "evidence": {key: target[key] for key in ("version", "commit", "tag", "release_id")},
    }
    return choice, source


def saved_publication_problem(channel, target, saved):
    previous = saved.get("evidence", {})
    version = previous.get("version")
    if not version:
        return None
    if version_key(target["version"]) < version_key(version):
        return f"{channel} 最新已保存发布 {version} 无法核对，暂停采用更旧版本"
    if version == target["version"] and (
        previous.get("commit") != target["commit"]
        or saved["source"]["pin"] != target["value"]["sha256"]
        or previous.get("release_id") != target["release_id"]
    ):
        return f"{channel} 同版本的 Release 身份、提交或 wheel 摘要已变化"
    return None


def local_wheel(path, saved, name, sha, git_url, commit):
    previous = saved.get("source", {})
    if not path and previous.get("pin") == sha:
        path = previous.get("url")
    if not path:
        raise ValueError(f"请获取 {name}，核对 SHA-256 {sha} 后提供持久本地 --wheel")
    path = Path(path).expanduser().resolve(strict=True)
    if path.name != name:
        raise ValueError(f"请提供已核对的 wheel {name}")
    source = Source("wheel", str(path), sha, git_url, commit)
    source.spec()
    return source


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
    git_url = Path(upstream["repository"]).as_uri() if repository else OFFICIAL
    source = local_wheel(wheel, saved, target["wheel"], target["sha256"], git_url, target["commit"])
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
    if have and target["status"] == "verified":
        result["template_comparison"] = compare_program(
            {"version": have, "source": project_state["value"].get("template_source")}, target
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
    elif target["status"] == "verified":
        name = target["value"]["name"]
        channel = "prerelease" if target["prerelease"] else "stable"
        result["acquire"] = {
            "url": target.get("url") or f"https://github.com/zhimiyouwu33/workflow-kit/releases/tag/{target['tag']}",
            "wheel": name,
            "select": f"devkit update --channel {channel} --wheel /绝对路径/{name}",
        }
    return result


def compare_program(program, target):
    source = program.get("source")
    same = None
    if source and source.get("pin") and source.get("kind") in {"wheel", "git"}:
        sha = target.get("sha256") or (target.get("value") or {}).get("sha256")
        if source["kind"] == "wheel":
            same = bool(sha and sha == source["pin"])
        else:
            same = not sha and source["pin"] == target.get("commit") and source.get("url") == OFFICIAL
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
