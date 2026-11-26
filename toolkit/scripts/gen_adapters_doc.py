"""技能与子 Agent 的命名规则、清单文档 docs/agents/skills.md（由 gen_adapters 调用）。"""

from __future__ import annotations

import re
from pathlib import Path

try:
    from . import gen_adapters_codex as cx
    from . import upstream_skills
except ImportError:
    import gen_adapters_codex as cx
    import upstream_skills

DOC_PATH = Path("docs/agents/skills.md")
SKILL_HEAD = ("名字", "来源", "触发", "档位", "Claude 用法", "Codex 用法", "说明")
AGENT_HEAD = ("名字", "来源", "档位", "说明")


def is_enabled(entry: dict) -> bool:
    return entry.get("enabled", True) is not False


def out_name(name: str, entry: dict) -> str:
    """生成名：只有 devkit 来源加前缀；缺省来源视为 project。"""
    return cx.PREFIX + name if entry.get("source", "project") == "devkit" else name


def skill_descriptions(cfg: dict, toolkit: Path) -> dict[str, str]:
    """各技能源文件 frontmatter 里的 description（读不到给空串）。"""
    found = {}
    for name, entry in cfg.get("skills", {}).items():
        f = upstream_skills.source_dir(toolkit, name, entry) / "SKILL.md"
        m = re.match(r"^---\n(.*?)\n---", f.read_text(encoding="utf-8"), re.S) if f.is_file() else None
        d = re.search(r"^description:\s*(.*)$", m.group(1), re.M) if m else None
        text = d.group(1).strip().strip('"') if d else ""
        found[name] = text.split("。")[0] + "。" if "。" in text else text  # 只取第一句，完整说明在技能正文
    return found


def rows(cfg: dict, descs: dict[str, str], all_items: bool = False) -> tuple[list[tuple], list[tuple]]:
    """(技能行, 子 Agent 行)；默认只含已启用的。行里的状态值放在最后一项。"""
    skills, agents = [], []
    for name, sc in cfg.get("skills", {}).items():
        if not (all_items or is_enabled(sc)):
            continue
        n = out_name(name, sc)
        manual = sc.get("invoke", "auto") == "manual"
        skills.append(
            (n, sc.get("source", "project"), "只许手动" if manual else "自动", sc.get("tier", ""), f"/{n}", f"${n}")
            + (descs.get(name, ""), is_enabled(sc))
        )
    for name, sa in cfg.get("subagents", {}).items():
        if all_items or is_enabled(sa):
            agents.append(
                (
                    out_name(name, sa),
                    sa.get("source", "project"),
                    sa.get("tier", ""),
                    sa.get("description", ""),
                    is_enabled(sa),
                )
            )
    return skills, agents


def _cell(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def _table(head: tuple, body: list[tuple]) -> list[str]:
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(_cell(c) for c in r[: len(head)]) + " |" for r in body]
    return lines


def render_md(cfg: dict, descs: dict[str, str]) -> bytes:
    skills, agents = rows(cfg, descs)
    lines = [
        "# 技能与子 Agent 清单",
        "",
        "<!-- 由 devkit gen 生成，不要手改；请修改 toolkit/agents.toml 与 toolkit/ 下的源文件 -->",
        "",
        "本项目当前启用的技能与子 Agent；技能在 Claude Code 里用 `/名字` 启动，在 Codex 里用 `$名字` 启动。",
        "",
        "## 技能",
        "",
        *_table(SKILL_HEAD, skills),
        "",
        "## 子 Agent（仅 Claude Code 与 Codex 用户级配置）",
        "",
        *_table(AGENT_HEAD, agents),
    ]
    return ("\n".join(lines) + "\n").encode()


def render_text(cfg: dict, descs: dict[str, str]) -> str:
    """`devkit skill list` 的文字版：与清单文档同样的列，已停用的加标注。"""
    skills, agents = rows(cfg, descs, all_items=True)
    out = ["技能：", "  " + "  ".join(SKILL_HEAD)]
    out += ["  " + "  ".join(r[:7]) + ("" if r[7] else "  （已停用）") for r in skills]
    out += ["", "子 Agent：", "  " + "  ".join(AGENT_HEAD)]
    out += ["  " + "  ".join(r[:4]) + ("" if r[4] else "  （已停用）") for r in agents]
    return "\n".join(out)
