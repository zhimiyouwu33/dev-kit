import gzip
import json
import subprocess
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.core import asset_docs

UPSTREAM = "https://example.org/official.git"


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def commit(root):
    git(root, "add", ".")
    git(root, "-c", "user.email=test@example.org", "-c", "user.name=Test", "commit", "-qm", "docs")
    return git(root, "rev-parse", "HEAD")


def sources(root):
    root.mkdir()
    git(root, "init", "-q")
    git(root, "remote", "add", "origin", UPSTREAM)
    (root / "docs").mkdir()
    for name, body in {
        "main.md": "# Official\n\nUse `lookup_account()` to find an account.\n",
        "same.md": "# Stable API\n",
        "remove.md": "# Removed API\n",
        "private.json": "private-token",
    }.items():
        (root / "docs" / name).write_text(body)
    return commit(root)


def command(root, output, pin, *extras):
    return [
        "asset",
        "sync",
        str(root),
        str(output),
        "--upstream",
        UPSTREAM,
        "--commit",
        pin,
        "--path",
        "docs",
        "--extension",
        ".md",
        *map(str, extras),
    ]


def test_sync_incremental_pins_committed_allowlist(tmp_path, capsys):
    root, first, second = [tmp_path / name for name in ("upstream", "first", "second")]
    pin = sources(root)
    assert main(command(root, first, pin)) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["added"] == ["docs/main.md", "docs/remove.md", "docs/same.md"]
    assert not (first / "files/official" / pin / "docs/private.json").exists()
    (root / "docs/main.md").write_text("# Changed\n")
    (root / "docs/remove.md").unlink()
    (root / "docs/added.md").write_text("# Added\n")
    assert main(command(root, second, commit(root), "--previous", first)) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["changed"] == ["docs/main.md"]
    assert result["added"] == ["docs/added.md"]
    assert result["removed"] == ["docs/remove.md"]
    assert result["reused"] == ["docs/same.md"]
    assert result["upstream_files_read"] == 2


def test_sync_rejects_dirty_wrong_source_and_links(tmp_path):
    root, out = tmp_path / "upstream", tmp_path / "out"
    pin = sources(root)
    (root / "docs/main.md").write_text("dirty")
    assert main(command(root, out, pin)) == 1
    git(root, "checkout", "--", "docs/main.md")
    git(root, "remote", "set-url", "origin", "https://example.org/other.git")
    assert main(command(root, out, pin)) == 1
    git(root, "remote", "set-url", "origin", UPSTREAM)
    (root / "docs/link.md").symlink_to("/etc/passwd")
    assert main(command(root, out, commit(root))) == 1
    assert not out.exists()


@pytest.mark.parametrize("kind", ["different", "oversized", "unsafe", "incomplete"])
def test_sync_never_publishes_incomplete_or_unsafe_snapshot(tmp_path, monkeypatch, kind):
    root, snapshot, out = [tmp_path / name for name in ("upstream", "snapshot", "out")]
    pin = sources(root)
    (snapshot / "docs").mkdir(parents=True)
    copied = "main.md" if kind != "incomplete" else "added.md"
    (snapshot / "docs" / copied).write_bytes((root / "docs/main.md").read_bytes())
    if kind == "different":
        (snapshot / "docs/main.md").write_text("# Different")
    elif kind == "oversized":
        monkeypatch.setattr(asset_docs, "MAX_FILE_BYTES", 1)
    elif kind == "unsafe":
        original = "# -----BEGIN PRIVATE KEY-----"
        (root / "docs/main.md").write_text(original)
        (snapshot / "docs/main.md").write_text(original)
        pin = commit(root)
    assert main(command(root, out, pin, "--snapshot", snapshot)) == 1
    assert not out.exists()


@pytest.fixture
def author_and_project(tmp_path, monkeypatch, capsys):
    root, build, project = [tmp_path / name for name in ("upstream", "build", "project")]
    pin = sources(root)
    assert main(command(root, build, pin)) == 0
    capsys.readouterr()
    project.mkdir()
    git(project, "init", "-q")
    git(project, "config", "devkit.intakeOwner", "owner")
    (project / "docs").mkdir()
    (project / "docs/INDEX.md").write_text("# Index\n")
    commit(project)
    monkeypatch.setenv("DEVKIT_SESSION_ID", "owner")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    descriptor = build / "asset.json"
    descriptor.write_text(
        json.dumps(
            {
                "format": 1,
                "id": "sample",
                "upstream": UPSTREAM,
                "versions": {"v1": pin},
                "parents": [],
                "license": "MIT",
                "sharing": "shareable",
                "omitted": "private",
                "maintainer": "owner",
                "files": [
                    str(path.relative_to(build / "files")) for path in (build / "files").rglob("*") if path.is_file()
                ],
            }
        )
    )
    return descriptor, project, pin


@pytest.mark.parametrize("defect", ["heading", "reference", "path-only", "kind", "document", "snippet"])
def test_receive_rejects_self_consistent_incomplete_index(tmp_path, author_and_project, capsys, defect):
    descriptor, project, pin = author_and_project
    index = descriptor.parent / "files" / asset_docs.index_member(pin)
    obj = json.loads(gzip.decompress(index.read_bytes()))
    docs = obj["documents"]
    rows = docs["docs/main.md"]["rows"]
    if defect in {"heading", "reference"}:
        rows[:] = [row for row in rows if row[1] != defect]
    elif defect == "path-only":
        del rows[1:]
    elif defect == "kind":
        rows[-1][1] = "heading"
    elif defect == "document":
        del docs["docs/main.md"]
    else:
        rows[-1][2] = "different"
    index.write_bytes(gzip.compress(json.dumps(obj).encode()))
    archive = tmp_path / "wrong.zip"
    assert main(["asset", "pack", str(descriptor), str(archive)]) == 0
    packed = json.loads(capsys.readouterr().out)
    assert (
        main(["asset", "receive", str(archive), "--sha256", packed["sha256"], "--root", str(project), "--apply"]) == 1
    )
    assert main(["asset", "show", "--root", str(project)]) == 0
    assert json.loads(capsys.readouterr().out)["assets"] == []


def test_find_verifies_only_selected_originals(tmp_path, author_and_project, capsys):
    descriptor, project, pin = author_and_project
    archive = tmp_path / "asset.zip"
    assert main(["asset", "pack", str(descriptor), str(archive)]) == 0
    packed = json.loads(capsys.readouterr().out)
    assert (
        main(
            [
                "asset",
                "receive",
                str(archive),
                "--sha256",
                packed["sha256"],
                "--root",
                str(project),
                "--apply",
            ]
        )
        == 0
    )
    received = json.loads(capsys.readouterr().out)
    original = Path(received["directory"]) / "files/official" / pin / "docs/main.md"
    query = ["asset", "find", "sample", packed["revision"], "v1", "lookup_account", "--root", str(project)]
    assert main(query) == 0
    found = json.loads(capsys.readouterr().out)
    assert found["original_bytes_read"] == original.stat().st_size
    assert found["originals_checked"] == 1
    assert found["hits"][0]["evidence_status"] == "verified"
    assert found["unverified_hits"] == []
    assert found["index_bytes_read"] > 0
    assert found["manifest_bytes_read"] > 0
    assert found["hits"][0]["path"] == "docs/main.md"
    assert found["hits"][0]["file"] == str(original)
    assert found["hits"][0]["line"] == 3
    assert found["hits"][0]["section"] == {"line": 1, "title": "Official"}
    original.write_text("# Different")
    for status in ("modified", "missing"):
        if status == "missing":
            original.unlink()
        assert main(query) == 0
        found = json.loads(capsys.readouterr().out)
        assert found["hits"] == []
        assert found["unverified_hits"][0]["evidence_status"] == status
        assert found["original_bytes_read"] == (0 if status == "missing" else len(b"# Different"))
    assert main(["asset", "find", "sample", packed["revision"], "v0", "lookup_account", "--root", str(project)]) == 1
    index = Path(received["directory"]) / "files" / asset_docs.index_member(pin)
    index.write_bytes(index.read_bytes() + b"x")
    assert main(["asset", "find", "sample", packed["revision"], "v1", "lookup_account", "--root", str(project)]) == 1


@pytest.mark.parametrize("defect", ["document-list", "empty-rows", "missing-heading"])
def test_sync_rejects_incomplete_previous_index(tmp_path, defect):
    root, first, target = (tmp_path / name for name in ("repo", "first", "later"))
    pin = sources(root)
    assert main(command(root, first, pin)) == 0
    index = first / "files" / asset_docs.index_member(pin)
    obj = json.loads(gzip.decompress(index.read_bytes()))
    if defect == "document-list":
        obj["documents"] = []
    else:
        rows = obj["documents"]["docs/main.md"]["rows"]
        if defect == "empty-rows":
            rows.clear()
        else:
            del rows[1]
    index.write_bytes(gzip.compress(json.dumps(obj).encode()))
    assert main(command(root, target, pin, "--previous", first)) == 1
    assert not target.exists()
