"""Recognize uv launchers only when they invoke the interpreter of the verified slot."""

import shlex
import tomllib
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.core.codex_skills import project_config
from devkit.core.project_program import _uses_slot_python


@pytest.mark.parametrize("slot", ["short", "x" * 128, "with spaces", "owner's project", "literal-$HOME"])
def test_slot_python_in_uv_trampoline(slot):
    python = Path("/slots") / slot / "bin/python"
    word = shlex.quote(str(python))
    uv_word = "'" + word + "'" if word == str(python) else word
    lines = ["#!/bin/sh", "'''exec' " + uv_word + ' "$0" "$@"', "' '''"]
    assert _uses_slot_python(lines, python)
    assert _uses_slot_python(["#!" + str(python)], python)
    assert not _uses_slot_python(lines, Path("/wrong/bin/python"))
    assert not _uses_slot_python([lines[0], lines[1] + " | other", lines[2]], python)


def test_normal_launch_binds_registered_sources_and_keeps_other_choices(tmp_path):
    root = tmp_path / "project"
    assert main(["init", str(root), "--name", "sample"]) == 0
    registry = tomllib.loads((root / "toolkit/agents.toml").read_text())
    foreign = str(tmp_path / "manual" / "SKILL.md")
    registry["codex_selection"] = {"exclude_paths": [foreign, "/not-installed/SKILL.md"]}
    listed = [{"name": "alternate", "path": foreign}, {"name": "untouched", "path": "/unrelated"}]
    records = [{"path": "/unrelated", "enabled": False}]
    config = {"config": {"skills": {"config": records}}}
    for name in ["domain-modeling", "devkit-kickoff", "tdd"]:
        listed.extend(
            [
                {"name": name, "path": str(root / ".agents/skills" / name / "SKILL.md")},
                {"name": name, "path": "/global/" + name},
            ]
        )
    registry["skills"]["tdd"]["enabled"] = False

    def result():
        return {
            row["path"]: row["enabled"]
            for row in tomllib.loads(project_config(root, registry, config, listed))["skills"]["config"]
        }

    got = result()
    assert got == {
        **{row["path"]: False for row in listed},
        str(root / ".agents/skills/domain-modeling/SKILL.md"): True,
        str(root / ".agents/skills/devkit-kickoff/SKILL.md"): True,
    }
    manual = str(root / ".agents/skills/domain-modeling/SKILL.md")
    only_local = [{"name": "domain-modeling", "path": manual}]
    meta = Path(manual).parent / "agents/openai.yaml"
    original = meta.read_bytes()
    meta.write_bytes(original.replace(b"false", b"true"))
    with pytest.raises(ValueError, match="核对"):
        project_config(root, registry, config, only_local)
    meta.write_bytes(original)
    records.append({"path": str(root / ".agents/skills/domain-modeling/SKILL.md"), "enabled": False})
    assert not result()[records[-1]["path"]]
    policy = root / ".agents/skills/devkit-kickoff/agents/openai.yaml"
    policy.parent.mkdir(exist_ok=True)
    policy.write_text("surprise")
    with pytest.raises(ValueError, match="不一致"):
        result()
    registry["codex_selection"]["exclude_paths"] = [str(root / ".agents/skills/domain-modeling/SKILL.md")]
    with pytest.raises(ValueError, match="项目外"):
        result()
    assert project_config(root, {"skills": {}}, config, listed) is None


def test_normal_launch_hides_last_stale_copy_after_disabling(tmp_path):
    project = str(tmp_path / ".agents/skills/tdd/SKILL.md")
    disabled = {"skills": {"tdd": {"source": "upstream", "enabled": False}}}
    host = {"config": {"skills": None}}
    listing = [{"name": "tdd", "path": project, "enabled": True}]
    selected = project_config(tmp_path, disabled, host, listing)
    assert tomllib.loads(selected)["skills"]["config"] == [{"path": project, "enabled": False}]
