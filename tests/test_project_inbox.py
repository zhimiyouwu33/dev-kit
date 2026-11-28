"""The project inbox contract at the install, read, write and recovery boundaries."""

import shutil
import zipfile
from pathlib import Path

import pytest
from conftest import git
from intake_fixture import authorized, cli, output

from devkit.core import adopt, manifest
from devkit.core.init import init_project
from devkit.core.templates import BASE_ROOT
from devkit.core.update_journal import Receipt
from devkit.runtime import docs_lint, intake_paths


def install_dirs(root):
    shutil.copytree(BASE_ROOT / "docs/research", root / "docs/research", dirs_exist_ok=True)
    return root / intake_paths.RAW, root / intake_paths.EXTRACTED


def test_init_visible_before_commit_and_after_fresh_checkout(tmp_path, monkeypatch):
    root = tmp_path / "project"
    init_project(root, "project")
    authorized(root, tmp_path, monkeypatch)
    raw = root / intake_paths.RAW
    scan = output(cli(root, "scan"))
    assert scan["inbox"] == str(raw) and scan["write_blocked"] and not scan["pending"]
    (raw / "sample.txt").write_text("private")
    assert cli(root, "receive", raw / "sample.txt").returncode == 1
    git(root, "config", "user.name", "fixture")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "add", "-A")
    git(root, "-c", "core.hooksPath=/dev/null", "commit", "-m", "fixture")
    clone = tmp_path / "new-checkout"
    git(tmp_path, "clone", "--quiet", str(root), str(clone))
    for directory in (intake_paths.RAW, intake_paths.EXTRACTED, Path("docs/research/notes")):
        assert (clone / directory).is_dir()
    assert not (clone / intake_paths.RAW / "sample.txt").exists()
    assert output(cli(clone, "scan"))["inbox"] == str(clone / intake_paths.RAW)


def test_receive_and_expand_multiple_origins(repo, tmp_path, monkeypatch):
    raw, extracted = install_dirs(repo)
    authorized(repo, tmp_path, monkeypatch)
    git(repo, "add", "docs/research")
    for name in ("one.zip", "two.zip"):
        with zipfile.ZipFile(raw / name, "w") as package:
            package.writestr("folder/Source DATA.md", name)
    (raw / "original.txt").write_bytes(b"private")
    source = raw / "nested"
    source.mkdir()
    (source / "README.md").write_bytes(b"custom")
    sources = (raw / "one.zip", raw / "two.zip", raw / "original.txt", source)
    assert set(output(cli(repo, "scan"))["pending"]) == set(map(str, sources))
    for path in sources:
        ident = output(cli(repo, "receive", path))["id"]
        dest = extracted / ident
        verified = output(cli(repo, "verify", ident, "--output", dest))
        assert verified["verified"] and cli(repo, "verify", ident, "--output", dest).returncode == 1
        if path.suffix == ".zip":
            assert (dest / "folder/Source DATA.md").read_text() == path.name
        elif path.is_dir():
            assert (dest / "README.md").read_bytes() == b"custom"
        else:
            assert (dest / path.name).read_bytes() == path.read_bytes()
    assert not any("Source DATA" in p for p in manifest.list_files(repo))
    issues = docs_lint.Linter(repo, False, False).run()
    assert not any("Source DATA" in issue.path for issue in issues)
    git(repo, "add", "-f", str(sources[0]))
    assert output(cli(repo, "scan"))["gap"]
    assert cli(repo, "receive", sources[1]).returncode == 1


def test_custom_committed_inbox_precedes_template(repo, tmp_path, monkeypatch):
    raw, _ = install_dirs(repo)
    authorized(repo, tmp_path, monkeypatch)
    path = repo / "docs/drop"
    path.mkdir()
    (path / "Private Bad File.md").write_text("unused")
    with (repo / ".gitignore").open("a") as f:
        f.write("\n/docs/drop/\n")
    layout = repo / "docs/architecture/layout.toml"
    layout.write_text('[intake_inboxes]\nroot = "docs/drop"\n')
    pending = output(cli(repo, "scan"))
    assert pending["layout_notice"] and pending["inbox"] == str(raw)
    git(repo, "add", "docs", ".gitignore")
    git(repo, "commit", "-m", "fixture: select custom inbox")
    assert output(cli(repo, "scan"))["inbox"] == str(path) != str(raw)
    assert not any("Private Bad" in p for p in manifest.list_files(repo))
    assert not any("Private Bad" in issue.path for issue in docs_lint.Linter(repo, False, False).run())


@pytest.mark.parametrize("rel,is_dir", [("docs/research/raw", False), ("docs/research/extracted/.gitignore", True)])
def test_adopt_detects_incompatible_paths_before_mutation(tmp_path, rel, is_dir):
    root = tmp_path / "adopt"
    path = root / rel
    path.parent.mkdir(parents=True)
    if is_dir:
        path.mkdir()
    else:
        path.write_text("prior source")
    before = sorted(root.rglob("*"))
    with pytest.raises(adopt.AdoptError, match="先保全"):
        adopt.adopt_project(root, "adopt")
    assert sorted(root.rglob("*")) == before


@pytest.mark.parametrize("rel", [intake_paths.RAW, intake_paths.EXTRACTED])
def test_restore_requires_privacy_before_any_write(repo, tmp_path, rel):
    receipt = Receipt(tmp_path / "update.json", {"stages": []})
    marker = repo / rel / ".gitignore"
    extra = repo / "other-created"
    backup = receipt.backup(repo, ["other-created", str(marker.relative_to(repo))])
    extra.write_text("created")
    marker.parent.mkdir(parents=True)
    marker.write_bytes(intake_paths.MARKER)
    receipt.after(repo, backup)
    receipt.restore(repo, False)
    secret = marker.parent / "private-data"
    secret.write_text("retained")
    for apply in (False, True):
        with pytest.raises(ValueError, match="移至仓外"):
            receipt.restore(repo, apply)
        assert marker.exists() and extra.exists() and secret.read_text() == "retained"
    secret.rename(tmp_path / "retained")
    receipt.restore(repo, True)
    assert not marker.exists() and not extra.exists()
