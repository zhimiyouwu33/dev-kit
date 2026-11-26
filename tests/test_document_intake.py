import hashlib
import json
import subprocess
import sys
import zipfile

from conftest import REPO, git


def test_shell_retains_feedback_and_commit_stays_strict(repo):
    bad = repo / "docs/Foreign-Package.zip"
    bad.write_bytes(b"source")
    lint = [sys.executable, str(repo / "toolkit/scripts/docs_lint.py"), "--hook"]
    hook = subprocess.run(lint, cwd=repo, input='{"tool_name":"Bash"}', capture_output=True, text=True)
    assert hook.returncode == 0
    assert "I002" in json.loads(hook.stdout)["hookSpecificOutput"]["additionalContext"]
    git(repo, "config", "core.hooksPath", "githooks")
    git(repo, "add", str(bad))
    assert git(repo, "commit", "-m", "docs: receive", check=False).returncode != 0
    bad.rename(repo / "foreign-package.zip")
    clean = subprocess.run(lint, cwd=repo, input='{"tool_name":"apply_patch"}', capture_output=True, text=True)
    assert clean.returncode == 0 and not clean.stdout


def test_private_zip_is_preserved_and_reused(tmp_path):
    source = tmp_path / "Old-Design.zip"
    raw = tmp_path / "archive"
    script = REPO / ".agents/skills/devkit-research-digest/receive_zip.py"
    command = [sys.executable, str(script), str(source), str(raw)]
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("design/README.md", "hello")
    key = hashlib.sha256(source.read_bytes()).hexdigest()
    for _ in range(2):
        subprocess.run(command, check=True, capture_output=True)
    assert list(raw.iterdir()) == [raw / key]
    assert (raw / key / "original.zip").read_bytes() == source.read_bytes()
    assert (raw / key / "files/design/README.md").read_text() == "hello"
    (raw / key / "files/design/README.md").write_text("different")
    assert subprocess.run(command, capture_output=True).returncode != 0
    assert (raw / key / "files/design/README.md").read_text() == "different"


def test_rejected_zip_keeps_destination_empty(tmp_path):
    raw = tmp_path / "archive"
    source = tmp_path / "invalid.zip"
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("../outside.txt", "fixture")
    command = [sys.executable, REPO / "toolkit/skills/research-digest/receive_zip.py", source, raw]
    assert subprocess.run(command, capture_output=True).returncode == 1
    assert list(raw.iterdir()) == []
    assert source.exists() and not (tmp_path / "outside.txt").exists()
