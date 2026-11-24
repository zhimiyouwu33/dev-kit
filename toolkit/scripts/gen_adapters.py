#!/usr/bin/env python3
"""由 toolkit/agents.toml 和 toolkit/skills、toolkit/agents 生成 Claude Code 与 Codex 的适配文件。

生成物：
  .claude/skills/<名字>/            Claude Code 技能，frontmatter 带 model、effort 等 Claude 扩展字段
  .claude/agents/<名字>.md          Claude Code 子 Agent
  .agents/skills/<名字>/            Codex 技能，只保留跨工具通用的 name 与 description
  toolkit/generated/codex-profiles/toolkit-<档位>.config.toml
                                    Codex 的 profile 文件，复制到 ~/.codex/ 后用 codex --profile 选用

用法：
  python3 toolkit/scripts/gen_adapters.py          生成
  python3 toolkit/scripts/gen_adapters.py --check  只检查生成物是否是最新的（CI 和 pre-commit 用）
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLKIT = ROOT / "toolkit"
BANNER = "<!-- 由 toolkit/scripts/gen_adapters.py 生成，请修改 toolkit/ 下的源文件，不要直接改这里 -->"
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


def load_config() -> dict:
    with open(TOOLKIT / "agents.toml", "rb") as f:
        return tomllib.load(f)


def build(cfg: dict) -> tuple[dict[Path, bytes], list[str]]:
    out: dict[Path, bytes] = {}
    errors: list[str] = []
    tiers = cfg.get("tiers", {})
    for t, v in tiers.items():
        eff = v.get("codex", {}).get("effort", "")
        if eff and eff not in CODEX_EFFORTS:
            errors.append(f"档位 {t} 的 codex.effort={eff} 不在 {sorted(CODEX_EFFORTS)} 内")

    skills_cfg = cfg.get("skills", {})
    skill_dirs = sorted(p for p in (TOOLKIT / "skills").iterdir() if p.is_dir())
    for d in skill_dirs:
        if d.name not in skills_cfg:
            errors.append(f"技能 {d.name} 没有在 agents.toml 中配置")
    for name in skills_cfg:
        if not (TOOLKIT / "skills" / name / "SKILL.md").exists():
            errors.append(f"agents.toml 配置了技能 {name}，但 toolkit/skills/{name}/SKILL.md 不存在")

    for d in skill_dirs:
        sc = skills_cfg.get(d.name)
        if sc is None or not (d / "SKILL.md").exists():
            continue
        tier = tiers.get(sc.get("tier", ""))
        if tier is None:
            errors.append(f"技能 {d.name} 的档位 {sc.get('tier')} 未定义")
            continue
        text = (d / "SKILL.md").read_text(encoding="utf-8")
        try:
            fm, body = split_frontmatter(text)
        except ValueError as e:
            errors.append(f"{d.name}/SKILL.md：{e}")
            continue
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
        fork = bool(sc.get("fork", False))

        # Claude
        c = tier["claude"]
        cl = ["---", f"name: {d.name}", f"description: {q(desc)}"]
        if c.get("model"):
            cl.append(f"model: {c['model']}")
        if c.get("effort"):
            cl.append(f"effort: {c['effort']}")
        if manual:
            cl.append("disable-model-invocation: true")
        if fork:
            cl += ["context: fork", "agent: general-purpose"]
        cl.append("---")
        claude_md = "\n".join(cl) + "\n" + BANNER + "\n" + body.lstrip("\n")
        # Codex
        cdesc = desc + (MANUAL_NOTE if manual else "")
        codex_md = f"---\nname: {d.name}\ndescription: {q(cdesc)}\n---\n{BANNER}\n" + body.lstrip("\n")

        for f in sorted(p for p in d.rglob("*") if p.is_file()):
            rel = f.relative_to(d)
            if rel.as_posix() == "SKILL.md":
                out[Path(".claude/skills") / d.name / rel] = claude_md.encode()
                out[Path(".agents/skills") / d.name / rel] = codex_md.encode()
            else:
                data = f.read_bytes()
                out[Path(".claude/skills") / d.name / rel] = data
                out[Path(".agents/skills") / d.name / rel] = data

    # 子 Agent（Claude）
    for name, sa in cfg.get("subagents", {}).items():
        src = TOOLKIT / "agents" / f"{name}.md"
        if not src.exists():
            errors.append(f"子 Agent {name} 缺少 toolkit/agents/{name}.md")
            continue
        tier = tiers.get(sa.get("tier", ""))
        if tier is None:
            errors.append(f"子 Agent {name} 的档位未定义")
            continue
        c = tier["claude"]
        fm = ["---", f"name: {name}", f"description: {q(sa['description'])}"]
        if sa.get("tools"):
            fm.append("tools: " + ", ".join(sa["tools"]))
        if c.get("model"):
            fm.append(f"model: {c['model']}")
        if c.get("effort"):
            fm.append(f"effort: {c['effort']}")
        fm.append("---")
        out[Path(".claude/agents") / f"{name}.md"] = ("\n".join(fm) + "\n" + BANNER + "\n" + src.read_text(encoding="utf-8")).encode()

    # Codex profiles
    for t, v in tiers.items():
        cx = v.get("codex", {})
        lines = ["# 由 toolkit/scripts/gen_adapters.py 生成。复制到 ~/.codex/ 后，用 codex --profile toolkit-" + t + " 选用"]
        if cx.get("model"):
            lines.append(f'model = "{cx["model"]}"')
        if cx.get("effort"):
            lines.append(f'model_reasoning_effort = "{cx["effort"]}"')
        out[Path("toolkit/generated/codex-profiles") / f"toolkit-{t}.config.toml"] = ("\n".join(lines) + "\n").encode()
    return out, errors


def managed_dirs(cfg: dict) -> list[Path]:
    dirs = [Path(".claude/skills") / n for n in cfg.get("skills", {})]
    dirs += [Path(".agents/skills") / n for n in cfg.get("skills", {})]
    return dirs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cfg = load_config()
    out, errors = build(cfg)
    if errors:
        for e in errors:
            print(f"E {e}", file=sys.stderr)
        return 1

    if a.check:
        stale = []
        for rel, data in out.items():
            p = ROOT / rel
            if not p.exists() or p.read_bytes() != data:
                stale.append(rel.as_posix())
        for d in managed_dirs(cfg):
            base = ROOT / d
            if base.is_dir():
                for f in base.rglob("*"):
                    if f.is_file() and f.relative_to(ROOT) not in out:
                        stale.append(f.relative_to(ROOT).as_posix() + "（多余）")
        if stale:
            print("生成物不是最新的，请运行 python3 toolkit/scripts/gen_adapters.py：", file=sys.stderr)
            for s in stale:
                print(f"  {s}", file=sys.stderr)
            return 1
        print(f"生成物是最新的（{len(out)} 个文件）")
        return 0

    for d in managed_dirs(cfg):
        shutil.rmtree(ROOT / d, ignore_errors=True)
    for rel, data in out.items():
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    print(f"已生成 {len(out)} 个文件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
