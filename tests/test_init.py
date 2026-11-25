import hashlib
import json
import subprocess
import sys

import pytest

from devkit.cli import main
from devkit.core.manifest import classify


@pytest.fixture(scope="module")
def proj(tmp_path_factory):
    d = tmp_path_factory.mktemp("init") / "demo"
    assert main(["init", str(d), "--name", "示例项目"]) == 0
    return d


def _run(proj, *args):
    return subprocess.run([sys.executable, *args], cwd=proj, text=True, capture_output=True)


@pytest.mark.parametrize(
    "args",
    [
        ["toolkit/scripts/docs_lint.py", "--strict"],
        ["toolkit/scripts/gen_adapters.py", "--check"],
        ["toolkit/scripts/deps_check.py"],
    ],
)
def test_scripts_pass(proj, args):
    r = _run(proj, *args)
    assert r.returncode == 0, r.stdout + r.stderr


def test_vendor_check_passes(proj):
    assert main(["vendor", "--root", str(proj), "--check"]) == 0


def test_placeholders_replaced(proj):
    text = (proj / "AGENTS.md").read_text(encoding="utf-8")
    assert "{{项目名}}" not in text and "示例项目" in text


def test_underscore_templates_kept_verbatim(proj):
    # 节点模板以后才会被复制成节点，日期等占位符必须留到那时再填
    state = (proj / "modules/_node-template/memory/STATE.md").read_text(encoding="utf-8")
    assert "{{" in state


def test_manifest(proj):
    data = json.loads((proj / ".devkit" / "manifest.json").read_text(encoding="utf-8"))
    files = data["files"]
    assert list(files) == sorted(files)
    assert ".devkit/manifest.json" not in files
    assert files["toolkit/scripts/docs_lint.py"]["class"] == "managed"
    for rel, info in files.items():
        assert info["sha256"] == hashlib.sha256((proj / rel).read_bytes()).hexdigest(), rel
        assert info["class"] == classify(rel)
    assert classify("docs/NAMING.md") == "merge"
    assert classify(".claude/skills/devkit-split/SKILL.md") == "managed"
    assert classify("docs/INDEX.md") == "scaffold"


def test_no_codex_hooks_and_git(proj):
    assert not (proj / ".codex" / "hooks.json").exists()
    assert (proj / ".git").is_dir()
    r = subprocess.run(["git", "config", "core.hooksPath"], cwd=proj, text=True, capture_output=True)
    assert r.stdout.strip() == "githooks"


def test_non_empty_dir_rejected(tmp_path, capsys):
    (tmp_path / "x.txt").write_text("hi")
    assert main(["init", str(tmp_path), "--name", "p"]) == 1
    assert "adopt" in capsys.readouterr().err


def test_merge_files_have_base(proj):
    files = json.loads((proj / ".devkit" / "manifest.json").read_text(encoding="utf-8"))["files"]
    merge = [r for r, i in files.items() if i["class"] == "merge"]
    assert merge
    for rel in merge:
        assert (proj / ".devkit/base" / rel).read_bytes() == (proj / rel).read_bytes(), rel
    others = [r for r, i in files.items() if i["class"] != "merge"]
    assert not any((proj / ".devkit/base" / r).exists() for r in others)


def test_gitignore_has_backup(proj):
    assert ".devkit/backup/" in (proj / ".gitignore").read_text(encoding="utf-8")


def test_all_git_hooks_are_executable(proj):
    # 全流程验收发现：commit-msg 曾因没有可执行权限被 git 跳过
    import os

    hooks = [p for p in (proj / "githooks").iterdir() if p.is_file()]
    assert {p.name for p in hooks} >= {"pre-commit", "commit-msg"}
    assert all(os.access(p, os.X_OK) for p in hooks)
