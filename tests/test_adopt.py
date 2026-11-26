import hashlib
import json
import subprocess
import sys

import pytest

from devkit.cli import main


def _git(d, *args):
    return subprocess.run(["git", *args], cwd=d, text=True, capture_output=True)


def _hashes(d):
    return {
        p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in d.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(d).parts
    }


def _lint(d):
    return subprocess.run(
        [sys.executable, str(d / "toolkit/scripts/docs_lint.py"), "--root", str(d)], text=True, capture_output=True
    )


def _manifest(d):
    return json.loads((d / ".devkit/manifest.json").read_text(encoding="utf-8"))


@pytest.fixture
def existing(tmp_path):
    d = tmp_path / "old"
    d.mkdir()
    _git(d, "init", "-b", "main")
    (d / "AGENTS.md").write_text("\n".join(f"规则 {i}" for i in range(120)) + "\n", encoding="utf-8")
    (d / "CLAUDE.md").write_text("普通内容\n", encoding="utf-8")
    (d / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
    (d / "README.md").write_text("# old\n", encoding="utf-8")
    (d / "src").mkdir()
    (d / "src/app.py").write_text("print(1)\n", encoding="utf-8")
    hook = d / ".git/hooks/pre-commit"
    hook.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    hook.chmod(0o755)
    return d


def test_adopt_keeps_existing_and_proposes(existing, capsys):
    hook = existing / "githooks/pre-commit"
    hook.parent.mkdir()
    hook.write_text("# custom hook")
    hook.chmod(0o640)
    before = _hashes(existing)
    assert main(["adopt", str(existing), "--name", "旧项目"]) == 0
    out = capsys.readouterr().out
    after = _hashes(existing)
    assert hook.stat().st_mode & 0o777 == 0o640
    assert all(after[k] == v for k, v in before.items())
    for rel in ("AGENTS.md", "CLAUDE.md", ".gitignore"):
        assert (existing / ".devkit/proposed" / rel).is_file()
        assert rel in out
    assert (existing / "README.md").read_text(encoding="utf-8") == "# old\n"
    assert _manifest(existing)["pending"] == sorted(_manifest(existing)["pending"])
    assert {"AGENTS.md", "CLAUDE.md", ".gitignore"} <= set(_manifest(existing)["pending"])
    assert _git(existing, "config", "--get", "core.hooksPath").stdout.strip() == ""
    assert "未设置 core.hooksPath" in out
    assert "adopt --done" in out


def test_pending_downgrades_then_done_restores(existing):
    assert main(["adopt", str(existing), "--name", "旧项目"]) == 0
    r = _lint(existing)
    assert "C001" in r.stdout and "S001" in r.stdout
    assert not any(ln.startswith("E") and "C001" in ln for ln in r.stdout.splitlines())
    assert "adopt 待合并" in r.stdout
    (existing / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    assert main(["adopt", "--done", "CLAUDE.md", "--root", str(existing)]) == 0
    assert "CLAUDE.md" not in _manifest(existing)["pending"]
    assert not (existing / ".devkit/proposed/CLAUDE.md").exists()
    assert "CLAUDE.md" in _manifest(existing)["files"]
    (existing / "CLAUDE.md").write_text("坏了\n", encoding="utf-8")
    r = _lint(existing)
    assert any(ln.startswith("E") and "C001" in ln for ln in r.stdout.splitlines())


def test_done_merge_class_saves_base(existing):
    assert main(["adopt", str(existing), "--name", "旧项目"]) == 0
    proposed = (existing / ".devkit/proposed/.gitignore").read_bytes()
    assert main(["adopt", "--done", ".gitignore", "--root", str(existing)]) == 0
    assert (existing / ".devkit/base/.gitignore").read_bytes() == proposed
    assert main(["adopt", "--done", "nope.md", "--root", str(existing)]) == 1


def test_sets_hooks_path_without_existing_hooks(tmp_path):
    d = tmp_path / "p"
    d.mkdir()
    _git(d, "init", "-b", "main")
    assert main(["adopt", str(d), "--name", "x"]) == 0
    assert _git(d, "config", "--get", "core.hooksPath").stdout.strip() == "githooks"
    for hook in ("pre-commit", "commit-msg"):
        assert (d / "githooks" / hook).stat().st_mode & 0o100
    assert _manifest(d)["pending"] == []


def test_non_git_dir_not_initialized(tmp_path, capsys):
    d = tmp_path / "plain"
    d.mkdir()
    assert main(["adopt", str(d), "--name", "x"]) == 0
    assert not (d / ".git").exists()
    assert "不是 git 仓库" in capsys.readouterr().out


def test_missing_directory(tmp_path):
    assert main(["adopt", str(tmp_path / "nope"), "--name", "x"]) == 1


def test_readopt_keeps_project_identity_and_upgrade_plan(tmp_path, capsys):
    d = tmp_path / "language-project"
    assert main(["init", str(d), "--name", "original", "--slug", "custom-id", "--lang", "python"]) == 0
    (d / ".gitignore").write_text("custom settings\n")
    before = _hashes(d)
    capsys.readouterr()
    assert main(["upgrade", "--dry-run", "--root", str(d)]) == 0
    plan = capsys.readouterr().out
    assert main(["adopt", str(d), "--name", "different"]) == 0
    assert "已接入" in capsys.readouterr().out
    assert _hashes(d) == before
    assert main(["upgrade", "--dry-run", "--root", str(d)]) == 0
    assert capsys.readouterr().out == plan


def test_readopt_preserves_unfinished_merge(existing, capsys):
    assert main(["adopt", str(existing), "--name", "x"]) == 0
    (existing / ".devkit/proposed/.gitignore").write_text("unfinished merge")
    snapshot = _hashes(existing)
    capsys.readouterr()
    assert main(["adopt", str(existing), "--name", "x"]) == 0
    assert ".gitignore" in capsys.readouterr().out
    assert _hashes(existing) == snapshot


@pytest.mark.parametrize("text", ["[", "null", "{}", '{"created":"yesterday","files":[]}'])
def test_unreadable_existing_manifest_stops_before_changes(existing, text, capsys):
    p = existing / ".devkit/manifest.json"
    p.parent.mkdir()
    p.write_text(text)
    snapshot = _hashes(existing)
    assert main(["adopt", str(existing), "--name", "x"]) == 1
    assert "恢复清单" in capsys.readouterr().err
    assert _hashes(existing) == snapshot
