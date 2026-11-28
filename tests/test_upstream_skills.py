"""Exercise the pinned native skills through init, skill, gen, adopt and upgrade."""

from __future__ import annotations

import hashlib
import re
import shutil
import tomllib
from pathlib import Path

import pytest
from conftest import REPO, run_script

from devkit.cli import main
from devkit.core.upgrade import UpgradeError, apply_upgrade, plan_upgrade

UPSTREAM = Path("toolkit/upstream/mattpocock")
TEMPLATE = REPO / "src/devkit/templates/project"
HOSTS = (Path(".claude/skills"), Path(".agents/skills"))
NAMES = {
    "codebase-design",
    "improve-codebase-architecture",
    "domain-modeling",
    "grill-with-docs",
    "grilling",
    "tdd",
    "code-review",
}


@pytest.fixture
def installed(tmp_path):
    project = tmp_path / "project"
    assert main(["init", str(project), "--name", "示例"]) == 0
    return project


def skill(project, *args):
    return main(["skill", "--root", str(project), *args])


def test_upstream_bytes_and_template_match_pinned_inventory(installed):
    source = REPO / UPSTREAM
    inventory = (source / "SOURCE.md").read_text(encoding="utf-8")
    assert "d1478fcb140db0b93c0c8df17bcfd311844749d0" in inventory
    inventory_files = {"SOURCE.md"}
    for path, digest in re.findall(r"^\| `([^\x60]+)` \| `([a-f0-9]{64})` \|$", inventory, re.M):
        rel = path.split("/", 2)[-1]
        data = (source / rel).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest, path
        inventory_files.add(rel)
    assert len(inventory_files) == 23
    for directory in (source, TEMPLATE / UPSTREAM, installed / UPSTREAM):
        assert {p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()} == inventory_files
        for rel in inventory_files:
            assert (directory / rel).read_bytes() == (source / rel).read_bytes()
    assert {p.name for p in source.iterdir() if p.is_dir()} == NAMES


def test_both_host_adapters_install_complete_bundles(installed):
    native = installed / UPSTREAM
    for name in NAMES:
        source = native / name
        for host in HOSTS:
            folder = installed / host / name
            assert (folder / "LICENSE").read_bytes() == (native / "LICENSE").read_bytes()
            assert not (installed / host / f"devkit-{name}").exists()
            for original in (p for p in source.rglob("*") if p.is_file()):
                rel = original.relative_to(source)
                got = (folder / rel).read_bytes()
                if name in {"code-review", "domain-modeling"} and host == HOSTS[0] and rel == Path("SKILL.md"):
                    got = got.replace(b"disable-model-invocation: true\n", b"", 1)
                if (
                    name in {"code-review", "domain-modeling"}
                    and host == HOSTS[1]
                    and rel == Path("agents/openai.yaml")
                ):
                    got = got.removesuffix(b"policy:\n  allow_implicit_invocation: false\n")
                assert got == original.read_bytes(), (name, host, rel)
    report = (installed / "docs/agents/skills.md").read_text(encoding="utf-8")
    for name in NAMES:
        assert f"/{name} | ${name} |" in report
    assert run_script(installed, "gen_adapters.py", "--check").returncode == 0


@pytest.mark.parametrize("host", HOSTS)
def test_skill_toggle_preserves_existing_host_skill(installed, host, capsys):
    assert skill(installed, "remove", "tdd") == 1
    assert skill(installed, "disable", "tdd") == 0
    assert (installed / UPSTREAM / "tdd/tests.md").is_file()
    assert all(not (installed / base / "tdd").exists() for base in HOSTS)
    user = installed / host / "tdd"
    user.mkdir()
    (user / "SKILL.md").write_text("User-owned TDD\n")
    (user / "private.md").write_text("Keep this too\n")
    config = installed / "toolkit/agents.toml"
    before = config.read_bytes()
    assert skill(installed, "enable", "tdd") == 1
    assert "冲突" in capsys.readouterr().err
    assert config.read_bytes() == before
    assert sorted(p.name for p in user.iterdir()) == ["SKILL.md", "private.md"]
    assert (user / "SKILL.md").read_text() == "User-owned TDD\n"
    assert all(not (installed / base / "tdd").exists() for base in HOSTS if base != host)
    assert run_script(installed, "gen_adapters.py", "--check").returncode == 0
    shutil.rmtree(user)
    assert skill(installed, "enable", "tdd") == 0
    assert all((installed / base / "tdd/mocking.md").is_file() for base in HOSTS)


def test_adopt_collision_leaves_project_alone(tmp_path, capsys):
    root = tmp_path / "existing"
    user = root / ".agents/skills/tdd"
    user.mkdir(parents=True)
    (user / "SKILL.md").write_text("original\n")

    assert main(["adopt", str(root), "--name", "示例"]) == 1

    assert ".agents/skills/tdd" in capsys.readouterr().err
    assert list(user.iterdir()) == [user / "SKILL.md"]
    assert (user / "SKILL.md").read_text() == "original\n"
    assert not (root / ".devkit").exists()
    assert not (root / "toolkit").exists()


def test_upgrade_refreshes_pristine_skills_and_detects_foreign_files(installed, tmp_path, capsys):
    proposed = tmp_path / "next-template"
    shutil.copytree(TEMPLATE, proposed)
    rel = Path("tdd/tests.md")
    source = proposed / UPSTREAM / rel
    previous = source.read_bytes()
    data = previous + b"\n# Simulated new upstream version\n"
    source.write_bytes(data)
    with pytest.raises(UpgradeError, match="SOURCE.md"):
        plan_upgrade(installed, template_dir=proposed)
    ledger = proposed / UPSTREAM / "SOURCE.md"
    ledger.write_text(
        ledger.read_text().replace(hashlib.sha256(previous).hexdigest(), hashlib.sha256(data).hexdigest())
    )
    plan = plan_upgrade(installed, template_dir=proposed)
    result = apply_upgrade(plan)
    assert result.checks_ok, result.lines
    for host in HOSTS:
        assert (installed / host / rel).read_bytes() == data

    user = installed / ".claude/skills/tdd/private.md"
    user.write_text("existing edit\n")
    receipt = installed / ".claude/skills/tdd/.devkit-upstream.json"
    original = receipt.read_bytes()
    assert main(["upgrade", "--dry-run", "--root", str(installed)]) == 1
    assert ".claude/skills/tdd" in capsys.readouterr().err
    assert user.read_text() == "existing edit\n"
    assert receipt.read_bytes() == original
    with pytest.raises(UpgradeError, match=r"\.claude/skills/tdd"):
        plan_upgrade(installed, template_dir=proposed)


def test_generation_refuses_missing_upstream_reference(installed):
    (installed / UPSTREAM / "tdd/mocking.md").unlink()
    before = (installed / HOSTS[1] / "tdd/SKILL.md").read_bytes()
    assert main(["gen", "--root", str(installed)]) == 1
    assert (installed / HOSTS[1] / "tdd/SKILL.md").read_bytes() == before


def test_codex_config_preserves_unrelated_selections():
    from devkit.core.codex_skills import scoped_config

    rows = [{"name": "tdd", "enabled": False}, {"path": "/else", "enabled": True}]
    paths = [{"name": "tdd", "path": "/project/tdd"}, {"name": "tdd", "path": "/user/tdd"}]
    config = tomllib.loads(scoped_config({"tdd": "/project/tdd"}, rows, paths))["skills"]["config"]
    assert config[:2] == rows
    assert config[2:] == [{"path": "/project/tdd", "enabled": True}, {"path": "/user/tdd", "enabled": False}]
    with pytest.raises(ValueError, match="尚未发现"):
        scoped_config({"tdd": "/missing"}, rows, paths)


def test_manual_conflicting_upstream_policy_is_not_silently_enabled(installed):
    from devkit.runtime.upstream_skills import bundle

    name = "code-review"
    root = installed / UPSTREAM
    meta = root / name / "agents/openai.yaml"
    before = meta.read_bytes()
    new = before + b"\npolicy:\n  allow_implicit_invocation: true\n"
    meta.write_bytes(new)
    ledger = root / "SOURCE.md"
    ledger.write_text(ledger.read_text().replace(hashlib.sha256(before).hexdigest(), hashlib.sha256(new).hexdigest()))
    with pytest.raises(ValueError, match="冲突"):
        bundle(installed / "toolkit", name, {"source": "upstream", "invoke": "manual"})
    assert meta.read_bytes() == new


def test_known_different_name_conflict_is_scoped_to_the_requested_path():
    from devkit.core.codex_skills import scoped_config

    selected = {"domain-modeling": "/project/domain/SKILL.md"}
    foreign = "/global/other-workflow/SKILL.md"
    listing = [
        {"name": "domain-modeling", "path": selected["domain-modeling"]},
        {"name": "other-workflow", "path": foreign},
    ]
    records = [{"path": "/keep", "enabled": False}]
    config = tomllib.loads(scoped_config(selected, records, listing, [foreign]))["skills"]["config"]
    assert records[0] in config
    assert {"path": foreign, "enabled": False} in config
    assert {"path": selected["domain-modeling"], "enabled": True} in config
    for excluded in ["/missing", selected["domain-modeling"]]:
        with pytest.raises(ValueError):
            scoped_config(selected, records, listing, [excluded])


def test_inspect_distinguishes_registry_from_generated_entry(installed, capsys):
    import json

    (installed / ".agents/skills/domain-modeling/SKILL.md").unlink()
    capsys.readouterr()
    assert main(["brief", "--inspect", "--root", str(installed)]) == 0
    output = json.loads(capsys.readouterr().out)["hookSpecificOutput"]["additionalContext"]
    assert "domain-modeling(手动, .agents 缺入口)" in output
    assert "README.md" in output and "缺少的依据" in output
    (installed / "toolkit/agents.toml").write_text("bad TOML")
    assert main(["brief", "--inspect", "--root", str(installed)]) == 0
    assert "项目技能登记未知" in capsys.readouterr().out


def test_native_unconfigured_host_accepts_one_session_exclusion(installed, monkeypatch):
    from devkit.core import codex_skills

    async def empty_host(root):
        return {"config": {"skills": None}}, [{"name": "outside", "path": "/global/outside/SKILL.md"}]

    monkeypatch.setattr(codex_skills, "read_host", empty_host)
    foreign = "/global/outside/SKILL.md"
    config = tomllib.loads(codex_skills.config_for(installed, [], [foreign]))
    assert config["skills"]["config"] == [{"path": foreign, "enabled": False}]
    with pytest.raises(ValueError, match="请指定"):
        codex_skills.config_for(installed, [], [])
