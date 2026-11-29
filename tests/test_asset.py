import hashlib
import json
import os
import stat
import subprocess
import zipfile
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.core import asset_package, asset_store
from devkit.runtime import intake_context


@pytest.fixture
def project(tmp_path, monkeypatch):
    root = tmp_path / "project"
    root.mkdir()
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("DEVKIT_SESSION_ID", "owner")
    for args in (["init", "-q"], ["config", "devkit.intakeOwner", "owner"]):
        subprocess.run(["git", *args], cwd=root, check=True)
    (root / "docs").mkdir()
    (root / "docs/INDEX.md").write_text("# Index\n")
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(
        ["git", "-c", "user.email=fixture@local", "-c", "user.name=Test", "commit", "-qm", "base"], cwd=root, check=True
    )
    return intake_context.worktree_context(root)


@pytest.fixture
def build(tmp_path):
    files = tmp_path / "files"
    files.mkdir()
    spec = dict(
        format=1,
        id="sample",
        upstream="example.org/sample",
        versions={"v1": "1" * 40},
        parents=[],
        license="MIT",
        sharing="shareable",
        omitted="runtime",
        maintainer="maint",
        files=["note"],
    )
    descriptor = tmp_path / "asset.json"

    def make(note="base", **changes):
        (files / "note").write_text(note)
        (files / "private").write_text("local-only")
        descriptor.write_text(json.dumps(spec | changes))
        output = tmp_path / (str(len(list(tmp_path.glob("*.zip")))) + ".zip")
        result = asset_package.pack(descriptor, output)
        return output, result["sha256"], result["revision"]

    return make


def test_preview_forward_fork_merge_and_replay(project, build, capsys):
    a, b, c = build()
    assert main(["asset", "receive", str(a), "--root", str(project.root), "--sha256", b]) == 0
    assert json.loads(capsys.readouterr().out)["relation"] == "first"
    assert asset_store.show(project) == {"assets": []}
    with zipfile.ZipFile(a) as z:
        assert set(z.namelist()) == {"asset.json", "files/note"}
    assert asset_store.receive(project, a, b, apply=True)["relation"] == "first"
    left, h, lrev = build("left", parents=[c])
    assert asset_store.receive(project, left, h, apply=True)["relation"] == "advance"
    right, rh, rrev = build("right", parents=[c])
    with pytest.raises(ValueError, match="分叉"):
        asset_store.receive(project, right, rh, apply=True)
    assert asset_store.show(project, "sample")["tips"] == [lrev]
    asset_store.receive(project, right, rh, apply=True, keep_fork=True)
    merged, mh, mrev = build("merged", parents=[lrev, rrev])
    asset_store.receive(project, merged, mh, apply=True)
    assert asset_store.receive(project, a, b, apply=True)["relation"] == "present"
    assert asset_store.show(project, "sample")["tips"] == [mrev]
    original = Path(asset_store.show(project, "sample", c)["directory"])
    assert (original / "files/note").read_text() == "base"
    (original / "files/note").write_text("local edit")
    with pytest.raises(ValueError, match="内容"):
        asset_store.receive(project, a, b, apply=True)


@pytest.mark.parametrize(
    "changes", [{"upstream": "unrelated.example"}, {"versions": {"v1": "2" * 40}}, {"parents": ["0" * 64]}]
)
def test_identity_conflict_preserves_original(project, build, changes):
    first, sha, rev = build()
    asset_store.receive(project, first, sha, apply=True)
    second, sha2, _ = build("next", **({"parents": [rev]} | changes))
    with pytest.raises(ValueError):
        asset_store.receive(project, second, sha2, apply=True)
    assert asset_store.show(project, "sample")["tips"] == [rev]


@pytest.mark.parametrize(
    "kind",
    [
        "checksum",
        "format",
        "member",
        "duplicate",
        "traversal",
        "absolute",
        "symlink",
        "case",
        "missing",
        "oversize",
        "private",
        "damaged",
    ],
)
def test_invalid_input_never_registers(project, build, tmp_path, kind, monkeypatch):
    original, _, _ = build()
    archive = tmp_path / "input.zip"
    with zipfile.ZipFile(original) as src:
        spec = json.loads(src.read("asset.json"))
    if kind == "format":
        spec["format"] = 2
    if kind == "private":
        spec["sharing"] = "private"
    with zipfile.ZipFile(archive, "w") as out:
        out.writestr("asset.json", json.dumps(spec))
        if kind != "missing":
            out.writestr("files/note", "different" if kind == "member" else "base")
        if kind == "duplicate":
            with pytest.warns(UserWarning, match="Duplicate"):
                out.writestr("files/note", "base")
        if kind in {"case", "traversal", "absolute"}:
            out.writestr({"case": "files/Note", "traversal": "files/../outside", "absolute": "/file"}[kind], "")
        if kind == "symlink":
            info = zipfile.ZipInfo("files/alias")
            info.external_attr = (stat.S_IFLNK | 0o777) << 16
            out.writestr(info, "note")
    if kind == "oversize":
        monkeypatch.setattr(asset_package, "MAX_FILES", 0)
    if kind == "damaged":
        archive.write_bytes(archive.read_bytes()[:8])
    sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    assert (
        main(
            [
                "asset",
                "receive",
                str(archive),
                "--root",
                str(project.root),
                "--sha256",
                "0" * 64 if kind == "checksum" else sha,
                "--apply",
            ]
        )
        == 1
    )
    assert asset_store.show(project) == {"assets": []}


def test_writer_and_authoring_boundaries(project, build, tmp_path, monkeypatch):
    archive, sha, _ = build()
    monkeypatch.setenv("DEVKIT_SESSION_ID", "reader")
    assert main(["asset", "receive", str(archive), "--root", str(project.root), "--sha256", sha, "--apply"]) == 1
    assert asset_store.show(project) == {"assets": []}
    (tmp_path / "files/note").unlink()
    os.symlink(tmp_path / "files/private", tmp_path / "files/note")
    with pytest.raises(ValueError, match="符号链接"):
        asset_package.pack(tmp_path / "asset.json", tmp_path / "output.zip")


def test_failed_first_install_never_appears(project, build, monkeypatch):
    archive, sha, _ = build()
    copy = asset_store.shutil.copytree

    def interrupted(src, dst, *args, **kwargs):
        assert asset_store.show(project) == {"assets": []}
        raise OSError("test staging interruption")

    monkeypatch.setattr(asset_store.shutil, "copytree", interrupted)
    with pytest.raises(OSError, match="interruption"):
        asset_store.receive(project, archive, sha, apply=True)
    assert asset_store.show(project) == {"assets": []}
    monkeypatch.setattr(asset_store.shutil, "copytree", copy)
    assert asset_store.receive(project, archive, sha, apply=True)["relation"] == "first"


def test_damaged_parent_blocks_successor(project, build):
    archive, sha, rev = build()
    asset_store.receive(project, archive, sha, apply=True)
    path = Path(asset_store.show(project, "sample", rev)["directory"]) / "files/note"
    path.write_text("damage")
    next_zip, next_sha, _ = build("successor", parents=[rev])
    with pytest.raises(ValueError, match="内容"):
        asset_store.receive(project, next_zip, next_sha, apply=True)
    assert asset_store.show(project, "sample")["tips"] == [rev]
    path.write_text("base")
    assert asset_store.receive(project, next_zip, next_sha, apply=True)["relation"] == "advance"


def test_owner_transfer_is_explicit_and_receiver_local(project, build, tmp_path):
    archive, sha, rev = build()
    asset_store.receive(project, archive, sha, apply=True)
    nxt, next_sha, next_rev = build("successor", parents=[rev], maintainer="second")
    preview = asset_store.receive(project, nxt, next_sha)
    assert preview["maintainer_changed"] and list(preview["files"]) == ["note"]
    with pytest.raises(ValueError, match="交接"):
        asset_store.receive(project, nxt, next_sha, apply=True)
    asset_store.receive(project, nxt, next_sha, apply=True, transfer="receiver decision 1")
    folder = Path(asset_store.show(project, "sample", next_rev)["directory"])
    assert (folder / "transfer.txt").read_text().strip() == "receiver decision 1"
    repeat = tmp_path / "portable.zip"
    assert asset_package.pack(folder / "asset.json", repeat)["sha256"] == next_sha
