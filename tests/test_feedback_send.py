import copy
import json
import subprocess
from pathlib import Path

import pytest

from devkit.core import feedback_send as remote

REPO = "example/project"
URL = "https://github.com/example/project/issues/7"


@pytest.fixture
def record():
    return {
        "id": "ab" * 16,
        "owner": "kit",
        "kind": "bug",
        "version": "0.2.0a1",
        "description": "private-only sample",
        "share_title": "Template generation",
        "share_body": "Expected two templates; found one.",
        "state": "draft",
    }


@pytest.fixture
def gh(monkeypatch):
    calls = []
    issues = []

    def run(argv, **kwargs):
        calls.append((argv, kwargs))
        assert kwargs["env"]["GH_HOST"] == "github.com"
        assert Path(kwargs["cwd"]).name.startswith("devkit-feedback-gh-")
        if argv[1:3] == ["repo", "view"]:
            assert argv[3] == "github.com/" + REPO
            output = json.dumps({"nameWithOwner": REPO, "hasIssuesEnabled": True})
        elif argv[1:3] == ["issue", "list"]:
            assert argv[argv.index("--state") + 1] == "all"
            output = json.dumps(issues)
        else:
            assert argv[1:3] == ["issue", "create"]
            assert argv[argv.index("--repo") + 1] == "github.com/" + REPO
            assert argv[argv.index("--body-file") + 1] == "-"
            issues.append({"url": URL, "body": kwargs["input"]})
            output = URL
        return subprocess.CompletedProcess(argv, 0, stdout=output, stderr="")

    monkeypatch.setattr(remote.subprocess, "run", run)
    return calls, issues


def test_sends_preview_and_reuses_receipt(record, gh):
    calls, issues = gh
    title, body, digest = remote.preview(record, REPO)
    assert "private-only" not in title + body
    saved = []

    def persist(item):
        saved.append(copy.deepcopy(item))

    assert remote.send(record, REPO.upper(), digest, persist) == URL
    assert [s["state"] for s in saved] == ["sending", "sent"]
    assert issues == [{"url": URL, "body": body}]
    assert remote.send(record, REPO, digest, persist) == URL
    assert len(calls) == 3


def test_recovery_after_missing_receipt_does_not_repost(record, gh):
    calls, issues = gh
    saved = {}

    def interrupted(item):
        if item["state"] == "sent":
            raise OSError("power loss before receipt rename")
        saved.update(copy.deepcopy(item))

    digest = remote.preview(record, REPO)[2]
    with pytest.raises(OSError):
        remote.send(record, REPO, digest, interrupted)
    assert saved["state"] == "sending" and len(issues) == 1
    recovered = issues.pop()
    with pytest.raises(ValueError, match="待核对"):
        remote.send(saved, REPO, digest, lambda _: None)
    other = "example/other"
    with pytest.raises(ValueError, match="原发送"):
        remote.send(saved, other, remote.preview(saved, other)[2], lambda _: None)
    issues.append(recovered)
    assert remote.send(saved, REPO, digest, lambda _: None) == URL
    assert sum(args[1:3] == ["issue", "create"] for args, _ in calls) == 1


def test_denies_wrong_approval_and_unknown_scope_offline(record, gh):
    calls, _ = gh
    digest = remote.preview(record, REPO)[2]
    for repo in ("example/other", "github.com/example/project", "../../project"):
        with pytest.raises(ValueError):
            remote.send(record, repo, digest, lambda _: None)
    record["share_body"] += " changed"
    with pytest.raises(ValueError, match="批准"):
        remote.send(record, REPO, digest, lambda _: None)
    record["owner"] = "unknown"
    with pytest.raises(ValueError, match="归属"):
        remote.preview(record, REPO)
    assert not calls


def test_read_error_preserves_draft(record, monkeypatch):
    def denied(*args, **kwargs):
        return subprocess.CompletedProcess(args, 1, stdout="", stderr="private diagnostic")

    monkeypatch.setattr(remote.subprocess, "run", denied)
    digest = remote.preview(record, REPO)[2]
    with pytest.raises(ValueError, match="权限") as error:
        remote.send(record, REPO, digest, lambda _: pytest.fail("no write expected"))
    assert "private diagnostic" not in str(error.value)
    assert record["state"] == "draft"


@pytest.mark.parametrize(
    "url", ["https://example.org/example/project/issues/7", "https://github.com/example/other/issues/7"]
)
def test_never_adopts_foreign_receipt(record, gh, url):
    _, issues = gh
    _, body, digest = remote.preview(record, REPO)
    issues.append({"url": url, "body": body})
    with pytest.raises(ValueError, match="链接"):
        remote.send(record, REPO, digest, lambda _: pytest.fail("no write expected"))
    assert record["state"] == "draft"


def test_create_timeout_is_ambiguous(record, gh, monkeypatch):
    original = remote.subprocess.run

    def simulate(argv, **kwargs):
        if argv[1:3] == ["issue", "create"]:
            raise subprocess.TimeoutExpired(argv, 45)
        return original(argv, **kwargs)

    monkeypatch.setattr(remote.subprocess, "run", simulate)
    digest = remote.preview(record, REPO)[2]
    with pytest.raises(ValueError, match="超时"):
        remote.send(record, REPO, digest, lambda _: None)
    assert record["state"] == "sending"
    with pytest.raises(ValueError, match="待核对"):
        remote.send(record, REPO, digest, lambda _: None)


def test_confirmed_create_denial_can_retry_after_permission_grant(record, gh, monkeypatch):
    runner = remote.subprocess.run

    def refuse_create(args, **kwargs):
        if args[1:3] == ["issue", "create"]:
            error = "issue create failed: GraphQL: Resource not accessible by integration (createIssue)"
            return subprocess.CompletedProcess(args, 1, stdout="", stderr=error)
        return runner(args, **kwargs)

    monkeypatch.setattr(remote.subprocess, "run", refuse_create)
    digest = remote.preview(record, REPO)[2]
    states = []
    with pytest.raises(ValueError, match="写入权限"):
        remote.send(record, REPO, digest, lambda item: states.append(item["state"]))
    assert states == ["sending", "draft"]
    monkeypatch.setattr(remote.subprocess, "run", runner)
    assert remote.send(record, REPO, digest, lambda _: None) == URL
    assert len(gh[1]) == 1


@pytest.mark.parametrize("case", ["no-cli", "disabled"])
def test_unavailable_channel_retains_shareable_export(record, monkeypatch, case):
    def unavailable(argv, **kwargs):
        if case == "no-cli":
            raise FileNotFoundError("gh")
        return subprocess.CompletedProcess(
            argv, 0, stdout=json.dumps({"nameWithOwner": REPO, "hasIssuesEnabled": False})
        )

    monkeypatch.setattr(remote.subprocess, "run", unavailable)
    _, body, digest = remote.preview(record, REPO)
    with pytest.raises(ValueError):
        remote.send(record, REPO, digest, lambda _: pytest.fail("unexpected write"))
    assert record["state"] == "draft" and remote.preview(record, REPO)[1] == body
