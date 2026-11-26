import subprocess
import sys

from conftest import REPO, git

TOOL = REPO / "toolkit/skills/release-notes/notes.py"


def test_version_notes_are_repeatable_and_use_candidate(repo):
    def run(*args, check=True):
        return subprocess.run([sys.executable, TOOL, *args], cwd=repo, capture_output=True, text=True, check=check)

    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    git(repo, "checkout", "-qb", "omitted")
    git(repo, "commit", "--allow-empty", "-qm", "fix: future")
    outside = git(repo, "rev-parse", "HEAD").stdout.strip()
    git(repo, "checkout", "-q", "main")
    for key in ["fix", "feature"]:
        git(repo, "commit", "--allow-empty", "-qm", key)
        for _ in range(2):
            run("add", "--id", key, "--commit", "HEAD", "--text", key + " 已验收")
    assert run("add", "--id", "later", "--commit", outside, "--text", "候选之外", check=False).returncode == 1
    git(repo, "add", "CHANGELOG.md")
    git(repo, "commit", "-qm", "docs: notes")
    draft = run("draft", "--base", base).stdout
    assert draft.count("已验收") == 2 and "候选之外" not in draft
    path = repo / "CHANGELOG.md"
    path.write_text(path.read_text().replace("## 未发布", "## 未发布\n\n## [0.2.0] - 2026-11-26"))
    git(repo, "commit", "-qam", "docs: prepare")
    assert run("draft", "--version", "0.2.0").stdout.split() == draft.split()
    assert run("draft", "--version", "0.3.0", check=False).returncode == 1
