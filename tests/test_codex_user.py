"""devkit gen --install-user：把 hooks 与子 Agent 装到 <home>/.codex/，不动用户其他配置。"""

from __future__ import annotations

import json
import shutil
import tomllib
from pathlib import Path

from devkit.cli import main
from devkit.core.codex_user import install_user

REPO = Path(__file__).resolve().parents[1]
OTHER = {"hooks": [{"type": "command", "command": "echo mine"}], "matcher": "Bash"}


def make_project(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    shutil.copytree(REPO / "toolkit/generated", root / "toolkit/generated")
    return root


def read_hooks(home: Path) -> dict:
    data = json.loads((home / ".codex/hooks.json").read_text(encoding="utf-8"))
    assert list(data) == ["hooks"], "Codex 的 hooks.json 只有顶层键 hooks"
    return data["hooks"]


def test_fresh_install_creates_files(tmp_path: Path):
    root, home = make_project(tmp_path), tmp_path / "home"
    install_user(root, home, apply=True)
    assert read_hooks(home) == json.loads((root / "toolkit/generated/codex-hooks.json").read_text(encoding="utf-8"))
    agent = home / ".codex/agents/devkit-tester.toml"
    assert agent.read_bytes() == (root / "toolkit/generated/codex-agents/devkit-tester.toml").read_bytes()
    assert tomllib.loads(agent.read_text(encoding="utf-8"))["name"] == "devkit-tester"


def test_appends_after_existing_entries_and_keeps_them(tmp_path: Path):
    root, home = make_project(tmp_path), tmp_path / "home"
    (home / ".codex").mkdir(parents=True)
    original = {"SessionStart": [OTHER, {"hooks": []}], "Stop": [OTHER]}
    path = home / ".codex/hooks.json"
    path.write_text(json.dumps({"hooks": original}), encoding="utf-8")
    install_user(root, home, apply=True)
    got = read_hooks(home)
    assert got["SessionStart"][:2] == original["SessionStart"]
    assert len(got["SessionStart"]) == 3
    assert "devkit-hook-form=" in got["SessionStart"][2]["hooks"][0]["command"]
    assert got["Stop"] == original["Stop"]
    assert list(got) == ["SessionStart", "Stop", "PostToolUse"]
    backups = list((home / ".codex").glob("hooks.json.*-devkit.bak"))
    assert len(backups) == 1
    assert json.loads(backups[0].read_text(encoding="utf-8")) == {"hooks": original}


def test_idempotent(tmp_path: Path):
    root, home = make_project(tmp_path), tmp_path / "home"
    install_user(root, home, apply=True)
    before = (home / ".codex/hooks.json").read_bytes()
    install_user(root, home, apply=True)
    assert (home / ".codex/hooks.json").read_bytes() == before
    assert not list((home / ".codex").glob("*.bak"))


def test_changed_command_is_replaced_in_place(tmp_path: Path):
    root, home = make_project(tmp_path), tmp_path / "home"
    old = {"hooks": [{"type": "command", "command": ": devkit-hook-form=0; old"}]}
    (home / ".codex").mkdir(parents=True)
    (home / ".codex/hooks.json").write_text(
        json.dumps({"hooks": {"SessionStart": [OTHER, old, OTHER]}}), encoding="utf-8"
    )
    install_user(root, home, apply=True)
    arr = read_hooks(home)["SessionStart"]
    assert len(arr) == 3
    assert arr[0] == OTHER and arr[2] == OTHER
    assert "devkit-hook-form=1" in arr[1]["hooks"][0]["command"]


def test_only_marked_agent_files_are_overwritten(tmp_path: Path):
    root, home = make_project(tmp_path), tmp_path / "home"
    agents = home / ".codex/agents"
    agents.mkdir(parents=True)
    (agents / "devkit-tester.toml").write_text("name = 'mine'\n", encoding="utf-8")
    (agents / "devkit-reviewer.toml").write_text("# devkit-agent-form=0 旧版\nx = 1\n", encoding="utf-8")
    (agents / "other.toml").write_text("keep\n", encoding="utf-8")
    install_user(root, home, apply=True)
    assert (agents / "devkit-tester.toml").read_text(encoding="utf-8") == "name = 'mine'\n"
    assert (agents / "devkit-reviewer.toml").read_bytes() == (
        root / "toolkit/generated/codex-agents/devkit-reviewer.toml"
    ).read_bytes()
    assert (agents / "other.toml").read_text(encoding="utf-8") == "keep\n"


def test_dry_run_writes_nothing(tmp_path: Path):
    root, home = make_project(tmp_path), tmp_path / "home"
    plan = install_user(root, home, apply=False)
    assert plan
    assert not home.exists()


def test_cli_without_yes_returns_1_and_writes_nothing(tmp_path: Path):
    root, home = make_project(tmp_path), tmp_path / "home"
    argv = ["gen", "--install-user", "--root", str(root), "--home", str(home)]
    assert main(argv) == 1
    assert not home.exists()
    assert main([*argv, "--yes"]) == 0
    assert (home / ".codex/hooks.json").exists()


def test_generated_kit_roles_follow_codex_tiers():
    import tomllib

    from devkit.runtime.gen_adapters_build import build, load_config

    toolkit = Path(__file__).resolve().parents[1] / "toolkit"
    cfg = load_config(toolkit)
    files, errors = build(cfg, toolkit)
    assert not errors
    assert Path(".claude/agents/devkit-diagrammer.md") not in files
    assert b"devkit-diagrammer" in files[Path(".agents/skills/devkit-diagram/SKILL.md")]
    assert b"devkit-diagrammer" not in files[Path(".claude/skills/devkit-diagram/SKILL.md")]
    for name, model, effort in [
        ("diagrammer", "gpt-6.2-sol", "medium"),
        ("tester", "gpt-6-luna", "high"),
        ("doc-keeper", "gpt-6-luna", "high"),
        ("reviewer", "gpt-6.2-astra", "high"),
    ]:
        rel = Path(f"toolkit/generated/codex-agents/devkit-{name}.toml")
        role = tomllib.loads(files[rel].decode())
        assert (role["model"], role["model_reasoning_effort"]) == (model, effort)
    cfg["subagents"]["tester"]["codex_effort"] = "invalid"
    assert build(cfg, toolkit)[1]
