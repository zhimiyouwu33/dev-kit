"""Regressions for interrupted updates, a removed hook, and candidate code in read-only preview."""

import json
import zipfile

import pytest
from brownfield_fixture import commit, git, put
from test_codex_user import make_project

from devkit.core import update_preview
from devkit.core.codex_user import install_user
from devkit.core.update_journal import Receipt
from devkit.core.update_source import Source, digest
from devkit.core.upgrade_worker import guard_inputs


def test_restore_crosses_retries_and_refuses_manual_edits(tmp_path):
    root, work = tmp_path / "project", tmp_path / "receipt"
    root.mkdir()
    work.mkdir()
    receipt = Receipt(work / "update.json", {"stages": []})
    target = root / "file"
    target.write_text("original")
    first = receipt.backup(root, ["file", "created"])
    target.write_text("half")
    (root / "created").write_text("created by update")
    receipt.after(root, first)
    second = receipt.backup(root, ["file"])
    target.write_text("final")
    receipt.after(root, second)
    target.write_text("manual")
    with pytest.raises(ValueError, match="状态已变"):
        receipt.restore(root, True)
    assert (root / "created").is_file()
    target.write_text("final")
    receipt.restore(root, True)
    assert target.read_text() == "original" and not (root / "created").exists()


def test_removed_or_unmarked_hooks_and_deleted_role_stay_removed(tmp_path):
    project = make_project(tmp_path)
    home = tmp_path / "home"
    install_user(project, home, True)
    path = home / ".codex/hooks.json"
    data = json.loads(path.read_text())
    data["hooks"]["SessionStart"].clear()
    data["hooks"]["PostToolUse"][0]["hooks"][0]["command"] = "echo disabled"
    path.write_text(json.dumps(data))
    role = home / ".codex/agents/devkit-tester.toml"
    role.unlink()
    for owner in (project, tmp_path / "another"):
        before = path.read_bytes()
        install_user(project, home, True, owner_root=owner)
        assert path.read_bytes() == before and not role.exists()


def test_git_and_wheel_static_preview_never_runs_a_candidate_backend(tmp_path):
    repo = tmp_path / "source"
    repo.mkdir()
    git(repo, "init", "-qb", "main")
    git(repo, "config", "user.name", "test")
    git(repo, "config", "user.email", "test@example.invalid")
    marker = tmp_path / "unexpected"
    put(repo, "src/devkit/__init__.py", f'__version__ = "0.1.0"\nopen({str(marker)!r}, "w").close()\n')
    put(repo, "pyproject.toml", '[build-system]\nrequires=[]\nbuild-backend="backend"\nbackend-path=["."]\n')
    put(repo, "backend.py", f'open({str(marker)!r}, "w").close()\n')
    revision = commit(repo, "test: candidate source")
    wheel = tmp_path / "devkit-0.1.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as fp:
        fp.writestr("devkit/__init__.py", (repo / "src/devkit/__init__.py").read_bytes())
    source = Source("wheel", str(wheel), digest(wheel), repo.as_uri(), revision)
    source.verify_build()
    static = update_preview.package(Source("git", repo.as_uri(), revision), tmp_path / "preview")
    assert static.version == "0.1.0" and not marker.exists()
    with zipfile.ZipFile(wheel, "a") as fp:
        fp.writestr("devkit/extra.py", "print(1)")
    with pytest.raises(ValueError, match="不同"):
        Source("wheel", str(wheel), digest(wheel), repo.as_uri(), revision).verify_build()


def test_legacy_candidate_cannot_follow_unchanged_baseline_symlink(tmp_path):
    root = tmp_path / "project"
    (root / ".devkit/base").mkdir(parents=True)
    (root / ".devkit/manifest.json").write_text(json.dumps({"files": {"rule": {}}}))
    outside = tmp_path / "outside"
    outside.write_text("fixed")
    (root / ".devkit/base/rule").symlink_to(outside)
    with pytest.raises(ValueError, match="符号链接"):
        guard_inputs(root)
    assert outside.read_text() == "fixed"


def test_two_lane_acceptance_requires_exact_lease_not_only_same_commit(tmp_path):
    from devkit.core.update_regions import _accepted
    from devkit.runtime import brownfield_gate, dispatch_context

    repo = tmp_path / "git"
    repo.mkdir()
    git(repo, "init", "-qb", "main")
    git(repo, "config", "user.name", "fixture")
    git(repo, "config", "user.email", "fixture@example.invalid")
    put(repo, "source.py", "# old")
    old = commit(repo, "test: pair base")
    dispatch_context.remember(repo, old, "core", "A", "")
    pointer = dispatch_context.current(repo)
    put(repo, "source.py", "# ticket")
    tip = commit(repo, "test: lane tip")
    put(repo, "peer.py", "# second ticket")
    combined = commit(repo, "test: accepted both")
    path = brownfield_gate.store(repo) / "candidates" / (combined + ".json")
    branch = "change/core/A"
    brownfield_gate.save(
        path,
        {
            "revision": combined,
            "passed": True,
            "selected": {"core": combined},
            "lanes": {branch: {"node": "core", "ticket": "A", "branch": branch, "tip": tip, "pointer": pointer}},
        },
    )
    assert _accepted(repo, combined, "core", tip, branch, pointer)
    dispatch_context.remember(repo, combined, "core", "A", pointer)
    assert not _accepted(repo, combined, "core", tip, branch, dispatch_context.current(repo))


def test_joint_restore_rechecks_branch_and_dispatch_after_confirmation(tmp_path, monkeypatch):
    from devkit.cli import main
    from devkit.core.update_regions import checkout_identity
    from devkit.runtime.dispatch_context import REF

    root = tmp_path / "project"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "test@invalid")
    put(root, ".devkit/manifest.json", "{}")
    put(root, "changed", "before")
    initial = commit(root, "base")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    receipt = Receipt.create(root=str(root), revision=initial, checkout=checkout_identity(root))
    records = receipt.backup(root, ["changed"])
    put(root, "changed", "after")
    receipt.after(root, records)
    args = ["update", "--restore-template", str(receipt.path), "--root", str(root)]

    def switch(_):
        git(root, "switch", "-qc", "discussion/intake")
        return "y"

    monkeypatch.setattr("builtins.input", switch)
    assert main([*args, "--apply"]) == 1
    assert (root / "changed").read_text() == "after"
    git(root, "switch", "-q", "main")
    git(root, "update-ref", REF, initial)
    assert main([*args, "--yes"]) == 1
    assert (root / "changed").read_text() == "after"
    git(root, "update-ref", "-d", REF)
    assert main([*args, "--yes"]) == 0
    assert (root / "changed").read_text() == "before"


@pytest.mark.parametrize("operation", ["--resume", "--restore-cli"])
def test_joint_retry_and_cli_restore_require_original_branch(tmp_path, monkeypatch, capsys, operation):
    from devkit.cli import main
    from devkit.core.update_regions import checkout_identity

    root = tmp_path / "project"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "test@invalid")
    put(root, ".devkit/manifest.json", "{}")
    initial = commit(root, "base")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    receipt = Receipt.create(root=str(root), revision=initial, checkout=checkout_identity(root))
    before = receipt.path.read_bytes()
    git(root, "switch", "-qc", "discussion/intake")
    assert main(["update", operation, str(receipt.path), "--root", str(root), "--yes"]) == 1
    assert "分支" in capsys.readouterr().err
    assert receipt.path.read_bytes() == before


def test_restore_prunes_only_new_empty_directories(tmp_path):
    root, work = tmp_path / "project", tmp_path / "receipt"
    work.mkdir()
    existing = root / "existing"
    existing.mkdir(parents=True)
    receipt = Receipt(work / "update.json", {"stages": []})
    files = ["existing/file", "a/b/skill/body", "a/local/also-created", "replacement/file"]
    records = receipt.backup(root, files)
    for rel in files:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("installed")
    receipt.after(root, records)
    (root / "a/local/user-note").write_text("keep")
    # Replace a new directory with a different inode carrying identical file content.
    (root / "replacement").rename(root / "moved")
    (root / "replacement").mkdir()
    (root / "replacement/file").write_text("installed")
    receipt.restore(root, False)
    assert all((root / rel).is_file() for rel in files)
    receipt.restore(root, True)
    assert existing.is_dir() and not list(existing.iterdir())
    assert not (root / "a/b").exists()
    assert (root / "a/local/user-note").read_text() == "keep"
    assert (root / "replacement").is_dir()
