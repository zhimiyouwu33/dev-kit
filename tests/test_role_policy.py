"""Host-local selection preserves a role, its effort, and the user budget."""

import pytest

from devkit.runtime.role_policy import select

CFG = """
[dispatch]
node_tier="standard"
[tiers.light.codex]
model="cheap"
[tiers.standard.codex]
model="first"
effort="medium"
alternatives=["second"]
max_attempts=2
[tiers.standard.claude]
model="native"
effort="high"
[subagents.reviewer]
tier="standard"
codex_effort="high"
[subagents.private]
tier="standard"
codex_only=true
"""


def test_independent_hosts_and_bounded_retry():
    assert select(CFG, "claude") == ("standard", "native", "high")
    assert select(CFG, "codex", "reviewer", ["first"]) == ("standard", "second", "high")
    for source, unavailable in (
        (CFG, ["first", "second"]),
        (CFG.replace("max_attempts=2", "max_attempts=1"), ["first"]),
    ):
        with pytest.raises(ValueError):
            select(source, "codex", unavailable=unavailable)
    with pytest.raises(ValueError):
        select(CFG, "claude", "private")
    with pytest.raises(ValueError):
        select(CFG.replace('["second"]', '["cheap"]'), "codex", unavailable=["first"])


def test_generated_delegate_uses_registered_role():
    from pathlib import Path

    from devkit.runtime.gen_adapters_build import build, load_config

    toolkit = Path(__file__).resolve().parents[1] / "toolkit"
    cfg = load_config(toolkit)
    cfg["subagents"]["diagrammer"]["enabled"] = False
    files, errors = build(cfg, toolkit)
    assert not errors
    body = files[Path(".agents/skills/devkit-diagram/SKILL.md")].decode()
    assert "已停用" in body and "实际派给" not in body
    cfg["skills"]["diagram"]["codex_delegate"] = "missing-role"
    assert any("未登记" in msg for msg in build(cfg, toolkit)[1])
