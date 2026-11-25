"""doctor 的重名检查（K4）：项目生成的子 Agent 与技能 vs 用户级同名项。"""

from __future__ import annotations

import tomllib
from pathlib import Path

from devkit.core.codex_user import AGENT_MARK
from devkit.core.doctor_types import OK, WARN, Check


def _devkit_made(path: Path) -> bool:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    return bool(lines) and AGENT_MARK in lines[0]


def _dirs(base: Path) -> set[str]:
    return {d.name for d in base.iterdir() if d.is_dir()} if base.is_dir() else set()


def _md_agents(base: Path) -> set[str]:
    return {f.stem for f in base.glob("*.md") if not _devkit_made(f)} if base.is_dir() else set()


def _toml_agents(base: Path) -> set[str]:
    names: set[str] = set()
    for f in sorted(base.glob("*.toml")) if base.is_dir() else []:
        if _devkit_made(f):
            continue
        try:
            name = tomllib.loads(f.read_text(encoding="utf-8")).get("name")
        except (OSError, tomllib.TOMLDecodeError):
            continue
        if isinstance(name, str):
            names.add(name)
    return names


def check_names(root: Path, home: Path) -> Check:
    name = "与用户级配置重名"
    proj_agents = _md_agents(root / ".claude/agents")
    proj_skills = _dirs(root / ".claude/skills") | _dirs(root / ".agents/skills")
    user_agents = _md_agents(home / ".claude/agents") | _toml_agents(home / ".codex/agents")
    user_skills = _dirs(home / ".claude/skills") | _dirs(home / ".agents/skills")
    found = [f"子 Agent {n}" for n in sorted(proj_agents & user_agents)]
    found += [f"技能 {n}" for n in sorted(proj_skills & user_skills)]
    if not found:
        return Check(name, OK, "没有重名")
    return Check(
        name,
        WARN,
        "；".join(found) + "（项目级会覆盖或遮蔽同名的用户级项，且无提示）",
        "重命名或删除用户级的同名子 Agent 与技能（位于 ~/.claude、~/.agents、~/.codex 下）",
    )
