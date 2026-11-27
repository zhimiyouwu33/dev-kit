import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from conftest import git
from design_pilot import PORT
from intake_fixture import authorized, cli, output
from test_r2_tickets import prepare

from devkit.runtime import receive_zip


def test_scan_and_unknown_actor_are_read_only(repo, tmp_path, monkeypatch):
    state = authorized(repo, tmp_path, monkeypatch)
    monkeypatch.setenv("DEVKIT_SESSION_ID", "reader")
    before = git(repo, "status", "--porcelain", "-uall").stdout
    scan = output(cli(repo, "scan"))
    assert scan["models"] == 0 and scan["pending"] == []
    assert scan["inbox"].endswith("/inbox/root")
    source = tmp_path / "paper.txt"
    source.write_text("test")
    assert cli(repo, "receive", source, "--owner", "reader").returncode == 1
    assert not state.exists()
    assert git(repo, "status", "--porcelain", "-uall").stdout == before


def test_same_bytes_are_shared_but_source_and_versions_remain_distinct(repo, tmp_path, monkeypatch):
    authorized(repo, tmp_path, monkeypatch)
    sources = [tmp_path / name for name in ("unsigned.md", "signed.md")]
    for source in sources:
        source.write_text("Same paragraph.\n\nChanged later.\n")
    first = output(cli(repo, "receive", sources[0]))
    again = output(cli(repo, "receive", sources[0]))
    assert again["id"] == first["id"] and again["reused"]
    assert again["analysis"]["files_computed"] == 0
    second = output(cli(repo, "receive", sources[1]))
    assert second["id"] != first["id"]
    assert first["object"] == second["object"]
    assert first["analysis"]["files_computed"] == 1
    assert second["analysis"]["files_computed"] == 0
    sources[0].write_text("Same paragraph.\n\nNew paragraph.\n")
    new = output(cli(repo, "receive", sources[0]))
    assert new["object"] != first["object"] and new["previous"] == first["id"]
    assert new["analysis"]["segments_computed"] == 1
    sources[0].write_text("Same paragraph.\n\nChanged later.\n")
    reverted = output(cli(repo, "receive", sources[0]))
    assert reverted["object"] == first["object"]
    assert reverted["id"] != first["id"] and reverted["previous"] == new["id"]
    assert reverted["analysis"]["files_computed"] == 0
    assert output(cli(repo, "receive", sources[0]))["id"] == reverted["id"]
    sources[0].write_text("A third edition.")
    third = output(cli(repo, "receive", sources[0]))
    assert third["previous"] == reverted["id"] and third["current"]
    assert not output(cli(repo, "show", reverted["id"]))["current"]


def test_linked_root_and_nested_regions_use_private_independent_domains(repo, tmp_path, monkeypatch):
    authorized(repo, tmp_path, monkeypatch)
    linked = tmp_path / "release-worktree"
    git(repo, "worktree", "add", "-b", "change/toolkit/bootstrap", str(linked))
    external = tmp_path / "design.txt"
    external.write_text("Shared text across two deliberately isolated permissions.")
    scan = output(cli(linked, "scan"))
    root_row = output(cli(linked, "receive", external))
    assert output(cli(repo, "scan"))["inbox"] == scan["inbox"]
    assert output(cli(repo, "show", root_row["id"]))["id"] == root_row["id"]

    for node in ("sales", "sales/private"):
        base = repo / "modules" / node
        (base / "spec").mkdir(parents=True)
        (base / "spec/SPEC.md").write_text("# Node fixture\n")
    layout = repo / "docs/architecture/layout.toml"
    layout.parent.mkdir(exist_ok=True)
    layout.write_text('[intake_inboxes]\n"sales/private" = "modules/sales/private/inbox"\n')
    ignored = repo / "modules/sales/private/inbox"
    with (repo / ".gitignore").open("a") as stream:
        stream.write("\n/modules/sales/private/inbox/\n")
    git(repo, "add", ".gitignore", "docs", "modules")
    git(repo, "commit", "-m", "docs: register intake hierarchy")
    home = repo / "modules/sales/private"
    ignored.mkdir()
    local = ignored / "design.txt"
    local.write_bytes(external.read_bytes())
    before = git(repo, "status", "--porcelain", "-uall").stdout
    assert output(cli(home / "spec", "scan"))["pending"] == [str(local)]
    assert cli(repo / "modules/sales", "receive", local).returncode == 1
    nested_row = output(cli(home, "receive", local))
    assert nested_row["analysis"]["files_computed"] == 1
    assert root_row["object"] == nested_row["object"]
    assert cli(repo, "show", nested_row["id"]).returncode == 1
    assert output(cli(home, "scan"))["pending"] == []
    assert git(repo, "status", "--porcelain", "-uall").stdout == before
    git(repo, "add", "-f", str(local))
    fallback = output(cli(home, "scan"))
    assert fallback["gap"] and Path(fallback["inbox"]) != ignored
    assert cli(home, "receive", local).returncode == 1


def test_legacy_receipt_and_new_collision_rejection(repo, tmp_path, monkeypatch):
    state = authorized(repo, tmp_path, monkeypatch)
    package = tmp_path / "old.zip"
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr("papers/..hidden", "Legacy fact")
        archive.writestr("./notes/brief.txt", "Earlier normalized path")
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    legacy = tmp_path / "old-receipts" / digest
    legacy.mkdir(parents=True)
    raw = legacy / "original.zip"
    raw.write_bytes(package.read_bytes())
    unpacked = receive_zip.unpack(raw, legacy / "files", legacy=True)
    (legacy / "receipt.json").write_text(json.dumps({"sha256": digest, "files": unpacked}))
    assert output(cli(repo, "verify", "--legacy", legacy))["verified"]
    assert cli(repo, "receive", package).returncode == 1
    assert not state.exists()
    with zipfile.ZipFile(package, "w") as archive:
        archive.writestr("folder/member.txt", "first")
        archive.writestr("Folder/member.txt", "collision")
    assert cli(repo, "receive", package).returncode == 1
    assert not state.exists()


def test_old_writer_cannot_publish_after_transfer_and_final_lock_blocks_transfer(tmp_path, monkeypatch):
    p = prepare(tmp_path)
    p.approve("fixture intake authority")
    state = authorized(p.root, tmp_path, monkeypatch)
    monkeypatch.setenv("DEVKIT_SESSION_ID", "lead")
    p.run("spawn", PORT, "--ticket", "T2", "--writer", "old-writer", "--receiver", "lead", "--root", p.root)
    checkout = p.worktree(PORT)
    source = tmp_path / "private.txt"
    source.write_text("Prepared outside the region lock.")
    pause = r"""
import sys
from devkit.cli import main
from devkit.runtime import intake_store
point = sys.argv[1]
original = getattr(intake_store, point)
def barrier(*args, **kwargs):
    value = original(*args, **kwargs) if point == "prepare" else None
    print("ready", flush=True)
    sys.stdin.readline()
    return value if point == "prepare" else original(*args, **kwargs)
setattr(intake_store, point, barrier)
sys.exit(main(["intake", "--root", sys.argv[2], "receive", sys.argv[3]]))
"""

    def wait_at(point):
        job = subprocess.Popen(
            [sys.executable, "-c", pause, point, str(checkout), str(source)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        assert job.stdout.readline().strip() == "ready"
        return job

    monkeypatch.setenv("DEVKIT_SESSION_ID", "old-writer")
    with wait_at("prepare") as old:
        p.run("spawn", "--stop-writer", "--decision", "stopped", "--root", checkout)
        monkeypatch.setenv("DEVKIT_SESSION_ID", "lead")
        p.run("spawn", "--transfer", "new-writer", "--decision", "accepted", "--root", checkout)
        _, error = old.communicate("\n", timeout=20)
        assert old.returncode == 1 and "只读" in error
    assert not state.exists()
    assert git(checkout, "status", "--porcelain", "-uall").stdout == ""
    # The resumed process now holds both locks. A competing stop and transfer must retry.
    monkeypatch.setenv("DEVKIT_SESSION_ID", "new-writer")
    with wait_at("commit_objects") as successor:
        denied = p.run("spawn", "--stop-writer", "--decision", "stop next", "--root", checkout, expected=1)
        assert "稍后重试" in denied.stderr
        stdout, error = successor.communicate("\n", timeout=20)
        assert successor.returncode == 0, error
    recovered = json.loads(stdout)
    assert output(cli(checkout / "modules" / PORT / "memory", "show", recovered["id"]))["id"] == recovered["id"]
    assert cli(p.root, "show", recovered["id"]).returncode == 1
