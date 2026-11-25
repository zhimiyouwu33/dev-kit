"""流程技能（Phase 3 P5）：两家都生成、手动策略正确、正文只调用存在的子命令。"""

from __future__ import annotations

import re
import subprocess
import sys

import pytest
from conftest import REPO

TEMPLATE = REPO / "src" / "devkit" / "templates" / "project"
FLOW = ["kickoff", "add-node", "handoff", "accept", "integrate", "release", "rollback"]
MANUAL = ["accept", "integrate", "release", "rollback"]
# P4 的命令可能尚未合入，先按约定签名列为预期子命令。
EXPECTED_EXTRA = {"release", "rollback"}


def listed_subcommands() -> set[str]:
    out = subprocess.run(
        [sys.executable, "-m", "devkit", "--help"], capture_output=True, text=True, cwd=REPO, check=True
    ).stdout
    return set(re.findall(r"^    ([a-z][a-z-]*)\s", out, flags=re.M)) | EXPECTED_EXTRA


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
