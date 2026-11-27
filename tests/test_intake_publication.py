import hashlib
import json
import subprocess
import sys
import zipfile

import pytest
from conftest import git
from intake_fixture import authorized, cli, output

from devkit.cli import main
from devkit.core import intake_publication


def test_region_host_git_placeholder_and_nested_repositories(tmp_path):
    from types import SimpleNamespace

    from devkit.core.intake_plan import target_paths

    node = "domains/sensor"
    base = tmp_path / "modules" / node
    notes = base / "research/notes"
    notes.mkdir(parents=True)
    ctx = SimpleNamespace(root=tmp_path, node=node, allowed=(f"modules/{node}",), inbox=tmp_path / "inbox")
    marker = base / ".git"
    marker.mkdir(mode=0o555)
    paths, *_ = target_paths(ctx, "receipt", "readings")
    assert paths["index"] == base / "INDEX.md"
    (notes / ".git").mkdir(mode=0o555)
    with pytest.raises(ValueError, match="嵌套 Git"):
        target_paths(ctx, "receipt", "readings")
    (notes / ".git").rmdir()
    marker.chmod(0o755)
    with pytest.raises(ValueError, match="嵌套 Git"):
        target_paths(ctx, "receipt", "readings")
    (marker / "HEAD").write_text("ref: refs/heads/main\n")
    marker.chmod(0o555)
    with pytest.raises(ValueError, match="嵌套 Git"):
        target_paths(ctx, "receipt", "readings")
    marker.chmod(0o755)
    (marker / "HEAD").unlink()
    marker.rmdir()
    marker.write_text("gitdir: elsewhere")
    with pytest.raises(ValueError, match="嵌套 Git"):
        target_paths(ctx, "receipt", "readings")
    marker.unlink()
    marker.symlink_to(tmp_path / "missing")
    with pytest.raises(ValueError, match="嵌套 Git"):
        target_paths(ctx, "receipt", "readings")


def test_mixed_zip_and_publication_replay(repo, tmp_path, monkeypatch):
    authorized(repo, tmp_path, monkeypatch)
    source = tmp_path / "package.zip"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("pack/design.md", "# Published")
        archive.writestr("pack/empty/", "")
        archive.writestr("pack/binary.bin", b"\0")
    row = output(cli(repo, "receive", source))
    assert row["kind"] == "zip"
    assert any(x["path"] == "pack/empty" and x["kind"] == "directory" for x in row["members"])
    assert row["analysis"]["unread"] == [{"path": "pack/binary.bin", "reason": "binary"}]
    restored = tmp_path / "restored.zip"
    assert output(cli(repo, "verify", row["id"], "--output", restored))["verified"]
    assert restored.read_bytes() == source.read_bytes()
    assert restored.stat().st_mode & 0o777 == 0o600
    plan = tmp_path / "plan.json"
    plan.write_text(
        json.dumps(
            {
                "status": "classified",
                "topics": ["design-review", "evidence"],
                "types": ["design", "unknown"],
                "areas": [],
                "uses": ["reference"],
                "unread": row["analysis"]["unread"],
                "questions": [],
                "members": [
                    {
                        "path": "pack/design.md",
                        "topics": ["design-review"],
                        "types": ["design"],
                        "areas": [],
                        "uses": ["reference"],
                    },
                    {
                        "path": "pack/binary.bin",
                        "topics": ["evidence"],
                        "types": ["unknown"],
                        "areas": [],
                        "uses": ["reference"],
                    },
                ],
            }
        )
    )
    assert output(cli(repo, "classify", row["id"], "--file", plan))["classification"]["status"] == "classified"
    index = repo / "docs/INDEX.md"
    plan.write_text(
        json.dumps(
            {
                "topic": "design-review",
                "title": "Mixed package",
                "summary": "The approved summary.",
                "expected": {
                    "index": hashlib.sha256(index.read_bytes()).hexdigest(),
                    "topic_index": None,
                    "source": None,
                    "summary": None,
                },
            }
        )
    )
    replace = intake_publication.atomic

    def interrupt(path, text):
        if path.name == "summary.md":
            raise OSError("controlled interruption")
        replace(path, text)

    with monkeypatch.context() as controlled:
        controlled.setattr(intake_publication, "atomic", interrupt)
        assert main(["intake", "--root", str(repo), "publish", row["id"], "--file", str(plan)]) == 1
    assert output(cli(repo, "scan"))["index_pending"] == [{"id": row["id"], "topic": "design-review"}]
    summary = repo / f"docs/research/notes/design-review/intake-{row['id']}/summary.md"
    summary.write_text("A competing edit.")
    assert cli(repo, "resume", row["id"]).returncode == 1
    assert summary.read_text() == "A competing edit."
    summary.unlink()
    published = output(cli(repo, "resume", row["id"]))
    assert published["status"] == "published"
    assert output(cli(repo, "resume", row["id"]))["status"] == "published"
    assert "docs/research/notes/design-review/INDEX.md" in index.read_text()
    assert str(tmp_path) not in (repo / published["paths"]["source"]).read_text()
    other_plan = json.loads(plan.read_text())
    other_plan["topic"] = "evidence"
    other_plan["expected"]["index"] = hashlib.sha256(index.read_bytes()).hexdigest()
    other_plan["summary"] = "One unread binary attachment."
    plan.write_text(json.dumps(other_plan))
    evidence = output(cli(repo, "publish", row["id"], "--file", plan))
    assert evidence["status"] == "published"
    assert "docs/research/notes/evidence/INDEX.md" in index.read_text()
    stable = index.read_bytes()
    assert output(cli(repo, "resume", row["id"], "--topic", "design-review")) == published
    assert stable == index.read_bytes()
    assert output(cli(repo, "show", row["id"]))["publications"] == {
        "design-review": "published",
        "evidence": "published",
    }
    linked = tmp_path / "other-edition"
    git(repo, "worktree", "add", "-b", "other-edition", str(linked))
    assert cli(linked, "resume", row["id"], "--topic", "design-review").returncode == 1
    assert not (linked / published["paths"]["source"]).exists()
    alternate = output(cli(linked, "show", row["id"]))
    assert alternate["publications"]["design-review"] == "open_target"
    assert alternate["publication_targets"]["design-review"] == str(repo)
    own = repo / published["paths"]["topic_index"]
    intact = own.read_text()
    own.write_text("\n".join(line for line in intact.splitlines() if "summary.md" not in line) + "\n")
    assert cli(repo, "resume", row["id"], "--topic", "design-review").returncode == 1
    assert output(cli(repo, "scan"))["followup"][0]["drifted_topics"] == ["design-review"]
    own.write_text(intact)
    lint = [sys.executable, str(repo / "toolkit/scripts/docs_lint.py"), "--root", str(repo)]
    assert subprocess.run(lint, capture_output=True).returncode == 0
    (repo / evidence["paths"]["summary"]).rename(repo / "moved.md")
    assert cli(repo, "resume", row["id"], "--topic", "evidence").returncode == 1
    check = subprocess.run(lint, capture_output=True, text=True)
    assert check.returncode == 1 and "I005" in check.stdout


@pytest.mark.parametrize("initial_status", ["classified", "pending"])
def test_scan_guides_classification_permission_and_remaining_topics(repo, tmp_path, monkeypatch, initial_status):
    authorized(repo, tmp_path, monkeypatch)
    raw = tmp_path / "candidate.txt"
    raw.write_text("One unassigned design proposal.")
    ident = output(cli(repo, "receive", raw))["id"]

    def followup():
        scan = output(cli(repo, "scan"))
        assert scan["models"] == 0 and scan["pending"] == []
        (entry,) = scan["followup"]
        assert entry["id"] == ident
        return entry

    assert followup()["next"] == "classify"
    brief = subprocess.run(
        [sys.executable, repo / "toolkit/scripts/session_brief.py", "--root", repo],
        capture_output=True,
        text=True,
        check=True,
    )
    notice = json.loads(brief.stdout)["hookSpecificOutput"]["additionalContext"]
    assert "待处理 1 件" in notice and raw.name not in notice and ident not in notice
    category = {
        "status": initial_status,
        "ownership": "pending",
        "topics": ["build", "workflow"],
        "types": ["design"],
        "areas": [],
        "uses": ["reference"],
        "unread": [],
        "questions": [],
    }
    plan = tmp_path / "plan.json"
    shared = {
        "topic": "build",
        "title": "Review candidate",
        "summary": "Scope remains open.",
        "expected": {
            "index": hashlib.sha256((repo / "docs/INDEX.md").read_bytes()).hexdigest(),
            "topic_index": None,
            "source": None,
            "summary": None,
        },
    }
    plan.write_text(json.dumps({**category, "sharing": "private"}))
    output(cli(repo, "classify", ident, "--file", plan))
    assert followup()["next"] == "private_only"
    plan.write_text(json.dumps({**shared, "share": True}))
    assert cli(repo, "publish", ident, "--file", plan).returncode == 1
    plan.write_text(json.dumps({**category, "sharing": "awaiting_permission"}))
    output(cli(repo, "classify", ident, "--file", plan))
    assert followup()["next"] == "await_permission"
    plan.write_text(json.dumps(shared))
    assert cli(repo, "publish", ident, "--file", plan).returncode == 1
    plan.write_text(json.dumps({**shared, "share": True}))
    partial = output(cli(repo, "publish", ident, "--file", plan))
    assert "- 状态：草稿" in (repo / partial["paths"]["source"]).read_text()
    assert "| 草稿 |" in (repo / partial["paths"]["topic_index"]).read_text()
    assert followup()["published_topics"] == ["build"]
    assert followup()["pending_topics"] == ["workflow"]
    plan.write_text(json.dumps({**category, "status": "classified", "ownership": "assigned"}))
    output(cli(repo, "classify", ident, "--file", plan))
    assert followup()["next"] == "review_publication"
    assert cli(repo, "resume", ident, "--topic", "build").returncode == 1
    shared["expected"] = {
        key: hashlib.sha256((repo / loc).read_bytes()).hexdigest() for key, loc in partial["paths"].items()
    }
    plan.write_text(json.dumps(shared))
    output(cli(repo, "publish", ident, "--file", plan))
    assert "- 状态：有效" in (repo / partial["paths"]["source"]).read_text()
    assert followup()["next"] == "publish"
