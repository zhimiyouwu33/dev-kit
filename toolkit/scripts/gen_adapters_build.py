"""由 agents.toml 与 toolkit 源文件计算全部生成物（由 gen_adapters 调用）。"""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

try:
    from . import gen_adapters_codex as cx
except ImportError:
    import gen_adapters_codex as cx
try:
    from . import gen_adapters_doc as doc
    from . import upstream_skills
except ImportError:
    import gen_adapters_doc as doc
    import upstream_skills

PREFIX = cx.PREFIX
BANNER = "<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->"
LEGACY_MARKER = "由 toolkit/scripts/gen_adapters.py 生成"
MANUAL_NOTE = "（仅在用户明确调用时使用，不要自动触发。）"
MAX_SKILL_LINES = 500
MAX_DESC = 1024
CODEX_EFFORTS = {"minimal", "low", "medium", "high", "xhigh"}


def q(s: str) -> str:
    """YAML 双引号字符串（JSON 是 YAML 的子集）。"""
    return json.dumps(s, ensure_ascii=False)


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        raise ValueError("缺少 frontmatter")
    fm: dict[str, str] = {}
    for ln in m.group(1).splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            fm[k.strip()] = v.strip()
    return fm, m.group(2)


def load_config(toolkit: Path) -> dict:
    with open(toolkit / "agents.toml", "rb") as f:
        return tomllib.load(f)


def _skill(d: Path, sc: dict, tier: dict, out: dict[Path, bytes], errors: list[str]) -> None:
    text = (d / "SKILL.md").read_text(encoding="utf-8")
    try:
        fm, body = split_frontmatter(text)
    except ValueError as e:
        errors.append(f"{d.name}/SKILL.md：{e}")
        return
    if fm.get("name") != d.name:
        errors.append(f"{d.name}/SKILL.md：name 必须等于目录名")
    desc = fm.get("description", "")
    if not desc:
        errors.append(f"{d.name}/SKILL.md：缺少 description")
    if len(desc) > MAX_DESC:
        errors.append(f"{d.name}/SKILL.md：description 超过 {MAX_DESC} 字符")
    if len(text.splitlines()) > MAX_SKILL_LINES:
        errors.append(f"{d.name}/SKILL.md：超过 {MAX_SKILL_LINES} 行，请把细节拆到 references/ 或 assets/")
    manual = sc.get("invoke", "auto") == "manual"
    name = doc.out_name(d.name, sc)

    c = tier.get("claude", {})
    cl = ["---", f"name: {name}", f"description: {q(desc)}"]
    if c.get("model"):
        cl.append(f"model: {c['model']}")
    if c.get("effort"):
        cl.append(f"effort: {c['effort']}")
    if manual:
        cl.append("disable-model-invocation: true")
    if sc.get("fork", False):
        cl += ["context: fork", "agent: general-purpose"]
    cl.append("---")
    claude_md = "\n".join(cl) + "\n" + BANNER + "\n" + body.lstrip("\n")
    cdesc = desc + (MANUAL_NOTE if manual else "")
    codex_md = f"---\nname: {name}\ndescription: {q(cdesc)}\n---\n{BANNER}\n" + body.lstrip("\n")

    if delegate := sc.get("codex_delegate"):
        notes = sc.get("codex_notes", "")
        codex_md += (
            "\n## Codex 委派\n\n当用户点名或手动调用本技能，或工作包授权执行本技能时，"
            f"由主会话实际派给 {delegate}，等待其回执。角色不可用时报告原因。\n"
            f"\n{notes}\n"
        )

    for f in sorted(p for p in d.rglob("*") if p.is_file()):
        rel = f.relative_to(d)
        if rel.as_posix() == "SKILL.md":
            out[Path(".claude/skills") / name / rel] = claude_md.encode()
            out[Path(".agents/skills") / name / rel] = codex_md.encode()
        else:
            data = f.read_bytes()
            out[Path(".claude/skills") / name / rel] = data
            out[Path(".agents/skills") / name / rel] = data
    if manual:
        out[Path(".agents/skills") / name / cx.OPENAI_YAML_REL] = cx.OPENAI_YAML.encode()


def _subagents(toolkit: Path, cfg: dict, out: dict[Path, bytes], errors: list[str]) -> None:
    tiers = cfg.get("tiers", {})
    for name, sa in cfg.get("subagents", {}).items():
        if not doc.is_enabled(sa):
            continue
        src = toolkit / "agents" / f"{name}.md"
        if not src.exists():
            errors.append(f"子 Agent {name} 缺少 toolkit/agents/{name}.md")
            continue
        tier = tiers.get(sa.get("tier", ""))
        if tier is None:
            errors.append(f"子 Agent {name} 的档位未定义")
            continue
        c = tier.get("claude", {})
        text = src.read_text(encoding="utf-8")
        full = doc.out_name(name, sa)
        fm = ["---", f"name: {full}", f"description: {q(sa['description'])}"]
        if sa.get("tools"):
            fm.append("tools: " + ", ".join(sa["tools"]))
        if c.get("model"):
            fm.append(f"model: {c['model']}")
        if c.get("effort"):
            fm.append(f"effort: {c['effort']}")
        fm.append("---")
        if not sa.get("codex_only", False):
            out[Path(".claude/agents") / f"{full}.md"] = ("\n".join(fm) + "\n" + BANNER + "\n" + text).encode()
        x = tier.get("codex", {})
        effort = sa.get("codex_effort", x.get("effort", ""))
        if not isinstance(effort, str) or (effort and effort not in CODEX_EFFORTS):
            errors.append(f"子 Agent {name} 的 Codex 深度无效：{effort}")
            continue
        out[Path("toolkit/generated/codex-agents") / f"{full}.toml"] = cx.agent_toml(
            full, sa["description"], effort, x.get("model", ""), text
        )


def build(cfg: dict, toolkit: Path) -> tuple[dict[Path, bytes], list[str]]:
    """返回 (相对项目根的路径 -> 内容, 错误列表)。"""
    out: dict[Path, bytes] = {}
    errors: list[str] = []
    tiers = cfg.get("tiers", {})
    for t, v in tiers.items():
        eff = v.get("codex", {}).get("effort", "")
        if eff and eff not in CODEX_EFFORTS:
            errors.append(f"档位 {t} 的 codex.effort={eff} 不在 {sorted(CODEX_EFFORTS)} 内")

    skills_cfg = cfg.get("skills", {})
    skill_dirs = sorted(p for p in (toolkit / "skills").iterdir() if p.is_dir())
    for d in skill_dirs:
        if d.name not in skills_cfg:
            errors.append(f"技能 {d.name} 没有在 agents.toml 中配置")
    for name in skills_cfg:
        sc = skills_cfg[name]
        if upstream_skills.is_upstream(sc):
            if not doc.is_enabled(sc):
                continue
            local = toolkit / "skills" / name
            if local.exists() or local.is_symlink():
                errors.append(f"上游技能 {name} 与 toolkit/skills/{name} 冲突，请保留项目副本并停用该上游技能")
                continue
            try:
                out.update(upstream_skills.bundle(toolkit, name, sc))
            except (OSError, ValueError) as exc:
                errors.append(f"上游技能 {name}：{exc}")
        elif not (toolkit / "skills" / name / "SKILL.md").exists():
            errors.append(f"agents.toml 配置了技能 {name}，但 toolkit/skills/{name}/SKILL.md 不存在")
    delegates = {doc.out_name(k, v): v for k, v in cfg.get("subagents", {}).items()}
    for d in skill_dirs:
        sc = skills_cfg.get(d.name)
        if sc is None or upstream_skills.is_upstream(sc) or not (d / "SKILL.md").exists() or not doc.is_enabled(sc):
            continue
        tier = tiers.get(sc.get("tier", ""))
        if tier is None:
            errors.append(f"技能 {d.name} 的档位 {sc.get('tier')} 未定义")
            continue
        delegate = sc.get("codex_delegate")
        if delegate and delegate not in delegates:
            errors.append(f"技能 {d.name} 引用了未登记的 Codex 角色 {delegate}")
            continue
        if delegate and not doc.is_enabled(delegates[delegate]):
            # Preserve independent-role boundaries when a project intentionally disables its recipient.
            sc = {**sc, "codex_delegate": None}
            _skill(d, sc, tier, out, errors)
            path = Path(".agents/skills") / doc.out_name(d.name, sc) / "SKILL.md"
            if path in out:
                out[path] += f"\n项目已停用原委派角色 {delegate}。需要独立执行的步骤应报告延期。\n".encode()
        else:
            _skill(d, sc, tier, out, errors)

    _subagents(toolkit, cfg, out, errors)
    for t, v in tiers.items():
        x = v.get("codex", {})
        lines = [f"# {LEGACY_MARKER}。复制到 ~/.codex/ 后，用 codex --profile toolkit-{t} 选用"]
        if x.get("model"):
            lines.append(f'model = "{x["model"]}"')
        if x.get("effort"):
            lines.append(f'model_reasoning_effort = "{x["effort"]}"')
        out[Path("toolkit/generated/codex-profiles") / f"toolkit-{t}.config.toml"] = ("\n".join(lines) + "\n").encode()
    out[cx.HOOKS_PATH] = cx.hooks_bytes()
    out[doc.DOC_PATH] = doc.render_md(cfg, doc.skill_descriptions(cfg, toolkit))
    return out, errors
