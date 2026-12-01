"""流程技能（Phase 3 P5）：两家都生成、手动策略正确、正文只调用存在的子命令。"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys

import pytest
from conftest import REPO, git

TEMPLATE = REPO / "src" / "devkit" / "templates" / "project"
FLOW = [
    "requirements-tree",
    "requirements-triage",
    "kickoff",
    "add-node",
    "handoff",
    "accept",
    "integrate",
    "release",
    "rollback",
]
MANUAL = ["accept", "integrate", "release", "rollback"]


def listed_subcommands() -> set[str]:
    out = subprocess.run(
        [sys.executable, "-m", "devkit", "--help"], capture_output=True, text=True, cwd=REPO, check=True
    ).stdout
    return set(re.findall(r"^    ([a-z][a-z-]*)\s", out, flags=re.M))


@pytest.mark.parametrize("root", [REPO, TEMPLATE], ids=["repo", "template"])
@pytest.mark.parametrize("name", FLOW)
def test_generated_for_both_agents(root, name):
    assert (root / f".claude/skills/devkit-{name}/SKILL.md").exists()
    assert (root / f".agents/skills/devkit-{name}/SKILL.md").exists()
    assert f"name: devkit-{name}\n" in (root / f".claude/skills/devkit-{name}/SKILL.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", FLOW)
def test_manual_policy(name):
    claude = (REPO / f".claude/skills/devkit-{name}/SKILL.md").read_text(encoding="utf-8")
    yaml = REPO / f".agents/skills/devkit-{name}/agents/openai.yaml"
    if name in MANUAL:
        assert "disable-model-invocation: true" in claude
        assert yaml.exists()
    else:
        assert "disable-model-invocation" not in claude
        assert not yaml.exists()


@pytest.mark.parametrize("name", FLOW)
def test_source_within_limit(name):
    assert len((REPO / f"toolkit/skills/{name}/SKILL.md").read_text(encoding="utf-8").splitlines()) <= 120
    assert (REPO / f"toolkit/skills/{name}/SKILL.md").read_bytes() == (
        TEMPLATE / f"toolkit/skills/{name}/SKILL.md"
    ).read_bytes()


def test_commands_in_bodies_exist():
    known = listed_subcommands()
    for name in FLOW:
        body = (REPO / f"toolkit/skills/{name}/SKILL.md").read_text(encoding="utf-8")
        for sub in re.findall(r"`devkit ([a-z][a-z-]*)", body):
            assert sub in known, f"{name} 调用了不存在的子命令 devkit {sub}"


def test_diagram_reuse_checks_tool_inputs_and_outputs(repo, tmp_path):
    source = "AGENTS.md"
    output = tmp_path / "view.html"
    output.write_bytes(b"verified")
    manifest = tmp_path / "manifest.json"
    record = {
        "renderer_commit": git(repo, "rev-parse", "HEAD").stdout.strip(),
        "inputs": {source: git(repo, "rev-parse", "HEAD:" + source).stdout.strip()},
        "files": {output.name: hashlib.sha256(output.read_bytes()).hexdigest()},
    }
    manifest.write_text(json.dumps(record))
    command = [
        sys.executable,
        str(TEMPLATE / ".agents/skills/devkit-diagram/view_status.py"),
        str(manifest),
        "--repo",
        str(repo),
        "--tool",
        str(repo),
    ]

    def status():
        return subprocess.run(command, capture_output=True).returncode

    assert status() == 0
    output.write_bytes(b"modified")
    assert status() == 1
    output.write_bytes(b"verified")
    (repo / "foreign-renderer-module").touch()
    assert status() == 1
    (repo / "foreign-renderer-module").unlink()
    record["inputs"][source] = "0" * 40
    manifest.write_text(json.dumps(record))
    assert status() == 1
    record["inputs"] = ["invalid"]
    manifest.write_text(json.dumps(record))
    assert status() == 2
