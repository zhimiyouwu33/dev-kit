import json
import subprocess
import sys

from conftest import git


def cli(root, *args):
    return subprocess.run(
        [sys.executable, "-m", "devkit", "intake", "--root", str(root), *map(str, args)],
        capture_output=True,
        text=True,
    )


def output(result):
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def authorized(repo, tmp_path, monkeypatch):
    state = tmp_path / "state"
    monkeypatch.setenv("XDG_STATE_HOME", str(state))
    monkeypatch.setenv("DEVKIT_SESSION_ID", "project-owner")
    git(repo, "config", "devkit.intakeOwner", "project-owner")
    return state
