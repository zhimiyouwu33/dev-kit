"""Project role ownership, host fallback and role retirement."""

import hashlib
import json
import shutil

import pytest
from doctor_fixtures import home, proj  # noqa: F401

from devkit.core import project_roles, upgrade_plan
from devkit.core.upgrade import apply_upgrade
from devkit.runtime import gen_adapters


def configuration(root, home, *, trusted=True):
    layer = {"name": {"type": "project", "dotCodexFolder": str(root / ".codex")}, "config": {}}
    if not trusted:
        layer["disabledReason"] = "untrusted"
    return {
        "config": {"projects": {str(root): {"trust_level": "trusted" if trusted else "untrusted"}}},
        "layers": [layer, {"name": {"type": "user", "file": str(home / "config.toml")}, "config": {}}],
    }


def test_effective_uses_rules_not_only_existing_files(proj, home):
    (proj / ".devkit").mkdir()
    (proj / ".devkit/manifest.json").write_text('{"files": {}}')
    wanted = proj / project_roles.GENERATED
    shutil.copytree(wanted, home / "agents")
    cfg = configuration(proj, home)
    assert not project_roles.effective(proj, cfg)[1]
    (wanted / "devkit-tester.toml").unlink()
    with pytest.raises(ValueError, match="登记规则"):
        project_roles.effective(proj, cfg)


def test_adopt_preserves_custom_and_checks_retired(proj, home, monkeypatch):
    (proj / ".devkit").mkdir()
    mf = proj / ".devkit/manifest.json"
    mf.write_text('{"files": {}, "template_version": "0.2.0a9"}')
    cfg = configuration(proj, home)
    monkeypatch.setattr(project_roles, "state", lambda *a, **kw: (cfg, []))
    assert project_roles.adopt(proj, home, False)
    assert not (proj / ".codex").exists()
    project_roles.adopt(proj, home, True)
    role = proj / ".codex/agents/devkit-tester.toml"
    assert (
        json.loads(mf.read_text())["files"][str(role.relative_to(proj))]["sha256"]
        == hashlib.sha256(role.read_bytes()).hexdigest()
    )
    assert not project_roles.effective(proj, cfg)[1]
    text = role.read_text() + "\n# kept\n"
    role.write_text(text)
    project_roles.adopt(proj, home, True)
    assert role.read_text() == text
    table = proj / "toolkit/agents.toml"
    table.write_text(table.read_text().replace("[subagents.tester]", "[subagents.tester]\nenabled = false"))
    assert gen_adapters.main(["--root", str(proj)]) == 0
    assert any("已停用角色 devkit-tester" in s for s in project_roles.effective(proj, cfg)[1])
    assert role.read_text() == text


def test_adopted_role_participates_in_upgrade_and_keeps_user_deletion(tmp_path):
    from devkit.cli import main

    root = tmp_path / "project"
    assert main(["init", str(root), "--name", "Demo"]) == 0
    mf = root / ".devkit/manifest.json"
    data = json.loads(mf.read_text())
    role = root / ".codex/agents/devkit-tester.toml"
    role.parent.mkdir(parents=True)
    role.write_bytes(b"previous generation\n")
    key = str(role.relative_to(root))
    data["files"][key] = {"class": "project-role", "sha256": hashlib.sha256(role.read_bytes()).hexdigest()}
    mf.write_text(json.dumps(data))
    plan = upgrade_plan.plan_upgrade(root)
    assert any(a.rel == key and a.kind == "overwrite" for a in plan.actions)
    apply_upgrade(plan)
    assert role.read_bytes() == (root / project_roles.GENERATED / role.name).read_bytes()
    assert json.loads(mf.read_text())["files"][key]["class"] == "project-role"
    role.unlink()
    assert not any(a.rel == key and a.kind == "create" for a in upgrade_plan.plan_upgrade(root).actions)
