"""技能的增删启停：对 toolkit/agents.toml 做最小文本编辑（保留注释与其他内容），再重新生成适配文件。"""

from __future__ import annotations

import re
import shutil
import tomllib
from pathlib import Path

from devkit.core.manifest import project_path
from devkit.runtime import gen_adapters, gen_adapters_build, gen_adapters_doc, upstream_skills

NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]*")
TIERS = ("light", "standard", "deep")
GENERATED_MARK = gen_adapters_build.LEGACY_MARKER


class SkillError(Exception):
    """技能操作的前置条件不满足。"""


def _toml_path(root: Path) -> Path:
    return root / "toolkit" / "agents.toml"


def _load(root: Path) -> dict:
    p = _toml_path(root)
    if not p.is_file():
        raise SkillError(f"找不到 {p}，请在 devkit 项目里运行或用 --root 指定")
    return tomllib.loads(p.read_text(encoding="utf-8"))


def resolve(root: Path, name: str) -> str:
    """接受源名或带前缀的生成名（列表里显示的是生成名），返回 agents.toml 里的源名。"""
    entries = _load(root).get("skills", {})
    if name not in entries and name.startswith("devkit-"):
        bare = name.removeprefix("devkit-")
        if entries.get(bare, {}).get("source") == "devkit":
            return bare
    return name


def _entry(root: Path, name: str) -> dict:
    entry = _load(root).get("skills", {}).get(name)
    if entry is None:
        raise SkillError(f"技能 {name} 不在 toolkit/agents.toml 里；用 devkit skill list 查看")
    return entry


def _block(lines: list[str], name: str) -> tuple[int, int] | None:
    """[skills.<name>] 的 (标题行, 结束行)；块内只含紧跟标题、中间没有空行和注释的行。"""
    for i, ln in enumerate(lines):
        if ln.strip() == f"[skills.{name}]":
            j = i + 1
            while j < len(lines) and lines[j].strip() and not lines[j].lstrip().startswith(("[", "#")):
                j += 1
            return i, j
    return None


def _lines(root: Path) -> list[str]:
    text = _toml_path(root).read_text(encoding="utf-8")
    return (text if text.endswith("\n") or not text else text + "\n").splitlines(keepends=True)


def _save(root: Path, lines: list[str]) -> None:
    _toml_path(root).write_text("".join(lines), encoding="utf-8")


def regenerate(root: Path) -> int:
    return gen_adapters.main(["--root", str(root)])


def list_text(root: Path) -> str:
    cfg = _load(root)
    return gen_adapters_doc.render_text(cfg, gen_adapters_doc.skill_descriptions(cfg, root / "toolkit"))


def matches_generated_index(root: Path, current: bytes) -> bool:
    """Regenerate the current index in memory using only ordinary project inputs and the installed renderer."""
    try:
        project_path(root, gen_adapters_doc.DOC_PATH.as_posix())
        registry = project_path(root, "toolkit/agents.toml")
        cfg = tomllib.loads(registry.read_text(encoding="utf-8"))
        cfg["skills"] = {name: entry for name, entry in cfg["skills"].items() if gen_adapters_doc.is_enabled(entry)}
        for name, entry in cfg["skills"].items():
            if not NAME_RE.fullmatch(name):
                return False
            source = upstream_skills.source_dir(Path("toolkit"), name, entry) / "SKILL.md"
            if not project_path(root, source.as_posix()).is_file():
                return False
        descriptions = gen_adapters_doc.skill_descriptions(cfg, root / "toolkit")
        return current == gen_adapters_doc.render_md(cfg, descriptions)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def new_skill(root: Path, name: str, manual: bool, tier: str, description: str | None) -> list[str]:
    if not NAME_RE.fullmatch(name):
        raise SkillError("名字只能用小写字母、数字、短横线，且不能以短横线开头")
    if name.startswith(gen_adapters_build.PREFIX):
        raise SkillError(f"名字不能以 {gen_adapters_build.PREFIX} 开头（该前缀留给 devkit 自带的技能）")
    if tier not in TIERS:
        raise SkillError(f"档位必须是 {'、'.join(TIERS)} 之一")
    cfg = _load(root)
    src = root / "toolkit" / "skills" / name
    if name in cfg.get("skills", {}) or src.exists():
        raise SkillError(f"技能 {name} 已存在")
    desc = " ".join((description or f"{name}：请补充这个技能做什么、何时使用。").split())
    src.mkdir(parents=True)
    (src / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {desc}\n---\n\n# {name}\n\n（在这里写技能的步骤与约束。）\n", encoding="utf-8"
    )
    entry = [
        f"[skills.{name}]\n",
        'source = "project"\n',
        f'tier = "{tier}"\n',
        f'invoke = "{"manual" if manual else "auto"}"\n',
    ]
    lines = _lines(root)
    last = [_block(lines, n) for n in cfg.get("skills", {})]
    at = max((b[1] for b in last if b), default=len(lines))
    lines[at:at] = ["\n", *entry]
    _save(root, lines)
    return [f"已新增技能 {name}（toolkit/skills/{name}/SKILL.md）"]


def set_enabled(root: Path, name: str, enabled: bool) -> list[str]:
    _entry(root, name)
    lines = _lines(root)
    b = _block(lines, name)
    if b is None:
        raise SkillError(f"技能 {name} 的写法不是 [skills.{name}] 小节，请手动编辑 toolkit/agents.toml")
    i, j = b
    has = [k for k in range(i + 1, j) if re.match(r"\s*enabled\s*=", lines[k])]
    if enabled:
        for k in reversed(has):
            del lines[k]
    elif has:
        lines[has[0]] = "enabled = false\n"
    else:
        lines.insert(j, "enabled = false\n")
    _save(root, lines)
    return [f"已{'启用' if enabled else '停用'}技能 {name}"]


def regenerate_toggle(root: Path, name: str, enabled: bool) -> int:
    config = _toml_path(root)
    baseline = config.read_bytes()
    msgs = set_enabled(root, name, enabled)
    rc = regenerate(root)
    if rc:
        config.write_bytes(baseline)
    else:
        print(*msgs, sep="\n")
    return rc


def remove_skill(root: Path, name: str) -> list[str]:
    entry = _entry(root, name)
    if entry.get("source") == "devkit" or upstream_skills.is_upstream(entry):
        raise SkillError(f"{name} 是 devkit 自带的技能，不能删除；用 devkit skill disable {name} 停用")
    lines = _lines(root)
    b = _block(lines, name)
    if b is None:
        raise SkillError(f"技能 {name} 的写法不是 [skills.{name}] 小节，请手动编辑 toolkit/agents.toml")
    i, j = b
    del lines[(i - 1 if i > 0 and not lines[i - 1].strip() else i) : j]
    _save(root, lines)
    shutil.rmtree(root / "toolkit" / "skills" / name, ignore_errors=True)
    for base in (".claude/skills", ".agents/skills"):  # 源文件没了，生成物里的资料无法再比对，按目录清掉
        skill_md = root / base / name / "SKILL.md"
        if skill_md.is_file() and GENERATED_MARK in skill_md.read_text(encoding="utf-8"):
            shutil.rmtree(root / base / name)
    return [f"已删除技能 {name}"]
