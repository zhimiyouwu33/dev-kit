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
