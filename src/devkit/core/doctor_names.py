"""doctor 的重名检查（K4）：项目生成的子 Agent 与技能 vs 用户级同名项。"""

from __future__ import annotations

import re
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


def _bundle(row):
    base = Path(row["path"]).parent
    try:
        if not (base / "SKILL.md").is_file():
            return None
        return {path.relative_to(base).as_posix(): path.read_bytes() for path in base.rglob("*") if path.is_file()}
    except OSError:
        return None


def _implicit_policy(bundle):
    metadata = bundle.get("agents/openai.yaml", b"").decode("utf-8", errors="replace")
    if "allow_implicit_invocation" not in metadata:
        return "未声明"
    policy = re.search(r"^policy:[ \t]*\n((?:[ \t]+[^\n]*\n?)+)", metadata, re.M)
    if policy:
        flag = re.search(r"^ +allow_implicit_invocation: *(true|false) *(?:#.*)?$", policy[1], re.M)
        if flag:
            return {"true": "允许", "false": "禁止"}[flag[1]]
    return "未知"


def _bundle_details(rows):
    bundles = [_bundle(row) for row in rows]
    if any(bundle is None for bundle in bundles):
        return "有副本不可读，正文、附属资料和触发策略差异未知"
    common = set.intersection(*(set(bundle) for bundle in bundles))
    extras = set.union(*(set(bundle) for bundle in bundles)) - common
    different = sorted(name for name in common if len({bundle[name] for bundle in bundles}) > 1)
    side = [
        f"{row['scope']} 独有/部分副本包含 {','.join(sorted(extras & bundle.keys()))}"
        for row, bundle in zip(rows, bundles, strict=True)
        if extras & bundle.keys()
    ]
    return "；".join(
        [
            ("共有文件有差异 " + ",".join(different)) if different else "共有文件一致",
            *side,
            "隐式调用配置 "
            + "、".join(
                f"{row['scope']} {_implicit_policy(bundle)}" for row, bundle in zip(rows, bundles, strict=True)
            ),
        ]
    )


def check_names(root: Path, home: Path, codex=None, listing=None) -> Check:
    name = "与用户级配置重名"
    proj_agents = _md_agents(root / ".claude/agents")
    proj_skills = _dirs(root / ".claude/skills") | _dirs(root / ".agents/skills")
    user_agents = _md_agents(home / ".claude/agents") | _toml_agents((codex or home / ".codex") / "agents")
    user_skills = _dirs(home / ".claude/skills") | _dirs(home / ".agents/skills")
    found = [f"子 Agent {n}" for n in sorted(proj_agents & user_agents)]
    found += [f"技能 {n}" for n in sorted(proj_skills & user_skills)]
    from devkit.runtime import upstream_skills

    for skill in upstream_skills.NAMES:
        rows = [row for row in (listing or []) if row["name"] == skill]
        if len(rows) < 2:
            continue
        found.append(
            skill
            + " "
            + "、".join(f"{row['scope']} {'启用' if row['enabled'] else '停用'} {row['path']}" for row in rows)
        )
        metadata_file = root / "toolkit/upstream/mattpocock/SOURCE.md"
        metadata = metadata_file.read_text() if metadata_file.is_file() else ""
        pinned = re.search(r"^# Matt Pocock 工程技能 (v[0-9.]+)$", metadata, re.M)
        found.append("项目收录版本 " + (pinned[1] if pinned else "未知") + "；用户安装版本未知")
        found.append(_bundle_details(rows))
    if not found:
        return Check(name, OK, "没有重名")
    return Check(
        name,
        WARN,
        "；".join(found) + "（重名本身不能判定优先级；未列出宿主读数的项目，其生效来源未知）",
        "保留用户配置；需项目固定版本时用 devkit skill codex-config <技能名> 选择本次会话",
    )
