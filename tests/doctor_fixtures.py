"""Isolated project and home shared by Doctor and project-role checks."""

import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import REPO


@pytest.fixture
def proj(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    dirs = (".claude", ".agents", "toolkit/generated", "toolkit/skills", "toolkit/upstream", "toolkit/agents")
    for directory in dirs:
        shutil.copytree(REPO / directory, root / directory)
    shutil.copy2(REPO / "toolkit/agents.toml", root / "toolkit/agents.toml")
    (root / "docs/agents").mkdir(parents=True)
    shutil.copy2(REPO / "docs/agents/skills.md", root / "docs/agents/skills.md")  # P5 起也是生成物
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "config", "core.hooksPath", "githooks"], cwd=root, check=True)
    return root


@pytest.fixture
def home(tmp_path: Path) -> Path:
    h = tmp_path / "home"
    h.mkdir()
    return h
