"""批准后的 GitHub Issue 发布。调用方负责在同一个项目锁内读取和写回记录。"""

import hashlib
import json
import os
import re
import subprocess
import tempfile


def validate_repo(repo: str) -> str:
    """仅允许显式的 github.com owner/name。gh 的默认仓库不参与路由。"""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}/[A-Za-z0-9_.-]{1,100}", repo):
        raise ValueError("请指定 GitHub 目标仓库 owner/name")
    if repo.split("/")[1] in (".", ".."):
        raise ValueError("目标仓库名称无效")
    return repo.lower()


def preview(record: dict, repo: str) -> tuple[str, str, str]:
    repo = validate_repo(repo)
    if record["owner"] not in ("kit", "project") or record["kind"] not in ("bug", "idea"):
        raise ValueError("请先确认反馈归属及类型")
    if not re.fullmatch(r"[a-f0-9]{32}", record["id"]):
        raise ValueError("反馈编号无效")
    title = record.get("share_title", "").strip()
    content = record.get("share_body", "").strip()
    if not title or len(title) > 256 or any(ord(c) < 32 for c in title):
        raise ValueError("请提供单行可共享标题，最多 256 个字符")
    if not content or "\0" in content:
        raise ValueError("请提供可共享正文")
    kind = "故障" if record["kind"] == "bug" else "建议"
    body = f"{content}\n\nKit 版本：{record['version']}\n反馈类型：{kind}\n反馈编号：{record['id']}"
    if len(body) > 65536:
        raise ValueError("反馈正文过长，请提供简短摘要")
    envelope = json.dumps([repo, title, body], ensure_ascii=False)
    return title, body, hashlib.sha256(envelope.encode()).hexdigest()


class _CreateDenied(ValueError):
    """GitHub explicitly denied the createIssue mutation."""


def _gh(args: list[str], cwd: str, body: str | None = None) -> str:
    env = {**os.environ, "GH_HOST": "github.com", "GH_PROMPT_DISABLED": "1"}
    env.pop("GH_REPO", None)
    env.pop("GH_DEBUG", None)
    try:
        proc = subprocess.run(
            ["gh", *args], cwd=cwd, env=env, input=body or "", text=True, capture_output=True, timeout=45
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError("GitHub CLI 不可用或请求超时；草稿仍在本机") from exc
    if proc.returncode:
        if (
            args[:2] == ["issue", "create"]
            and re.search(
                r"GraphQL: Resource not accessible by (?:personal access token|integration) \(createIssue\)\s*$",
                proc.stderr,
                re.IGNORECASE,
            )
            and not proc.stdout.strip()
        ):
            raise _CreateDenied("GitHub 拒绝创建 Issue，请更新 Issues 写入权限后重试")
        # gh may include request or credential details on stderr. Keep local output bounded.
        raise ValueError("GitHub 请求失败，请核对登录账号、Issues 权限和网络；草稿仍在本机")
    return proc.stdout.strip()


def _url(repo: str, url: str) -> str:
    if not re.fullmatch(rf"https://github\.com/{re.escape(repo)}/issues/[1-9][0-9]*", url, re.IGNORECASE):
        raise ValueError("Issue 链接与目标仓库不符，请核对回执")
    return url


def _remote_issue(record: dict, repo: str, cwd: str) -> str | None:
    target = "github.com/" + repo
    info = json.loads(_gh(["repo", "view", target, "--json", "nameWithOwner,hasIssuesEnabled"], cwd))
    if str(info.get("nameWithOwner", "")).lower() != repo or info.get("hasIssuesEnabled") is not True:
        raise ValueError("目标仓库已更名或关闭 Issues，请重新核对")
    raw = _gh(
        [
            "issue",
            "list",
            "--repo",
            target,
            "--state",
            "all",
            "--search",
            record["id"] + " in:body",
            "--limit",
            "100",
            "--json",
            "url,body",
        ],
        cwd,
    )
    issues = json.loads(raw)
    if not isinstance(issues, list):
        raise ValueError("GitHub 查询结果无效")
    marker = f"反馈编号：{record['id']}"
    found = [_url(repo, i["url"]) for i in issues if marker in i["body"].splitlines()]
    if len(found) > 1:
        raise ValueError("同一反馈编号匹配多个 Issue，请人工核对")
    return found[0] if found else None


def send(record: dict, repo: str, approved_digest: str, save) -> str:
    """在创建前持久保存目标与意图，未知结果重试时只做只读查重。"""
    repo = validate_repo(repo)
    title, body, digest = preview(record, repo)
    if not approved_digest or approved_digest != digest:
        raise ValueError("预览已变化或缺少批准，请核对目标、标题和正文")
    state = record["state"]
    if state not in ("draft", "sending", "sent"):
        raise ValueError("反馈发送状态无效")
    if state != "draft" and (record.get("repo") != repo or record.get("digest") != digest):
        raise ValueError("原发送与本次目标或正文不符，请核对原始回执")
    if state == "sent":
        return _url(repo, record["url"])
    with tempfile.TemporaryDirectory(prefix="devkit-feedback-gh-") as cwd:
        url = _remote_issue(record, repo, cwd)
        if url is None:
            if state == "sending":
                raise ValueError("上次发送结果待核对。请稍后凭原编号重试查询；本次未再次建单")
            record.update(state="sending", repo=repo, digest=digest)
            save(record)
            try:
                result = _gh(
                    ["issue", "create", "--repo", "github.com/" + repo, "--title", title, "--body-file", "-"], cwd, body
                )
            except _CreateDenied:
                record["state"] = "draft"
                save(record)
                raise
            url = _url(repo, result)
        record.update(state="sent", url=url, repo=repo, digest=digest)
        save(record)
        return url
