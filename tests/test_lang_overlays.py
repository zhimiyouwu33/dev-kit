"""语言叠加层覆盖底座文件时只能比底座多内容（ADR 0021）。"""

from __future__ import annotations

import difflib

import pytest

from devkit.core.templates import BASE_ROOT, LANG_ROOT, OVERRIDABLE, available_langs

LANGS = available_langs()


def texts(lang: str, rel: str) -> tuple[list[str], list[str]]:
    base = (BASE_ROOT / rel).read_text(encoding="utf-8").splitlines()
    over = (LANG_ROOT / lang / rel).read_text(encoding="utf-8").splitlines()
    return base, over


def overridden(lang: str) -> list[str]:
    return [rel for rel in OVERRIDABLE if (LANG_ROOT / lang / rel).is_file() and (BASE_ROOT / rel).is_file()]


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("rel", ["docs/tech-stack.md", ".gitignore"])
def test_ledger_and_gitignore_contain_all_base_lines(lang: str, rel: str):
    if rel not in overridden(lang):
        pytest.skip(f"{lang} 不覆盖 {rel}")
    base, over = texts(lang, rel)
    missing = [ln for ln in base if ln not in over]
    assert not missing, missing


@pytest.mark.parametrize("lang", LANGS)
def test_agents_differs_only_in_commands_section(lang: str):
    if "AGENTS.md" not in overridden(lang):
        pytest.skip(f"{lang} 不覆盖 AGENTS.md")
    base, over = texts(lang, "AGENTS.md")
    start = base.index("## 命令")
    end = next(i for i in range(start + 1, len(base)) if base[i].startswith("## "))
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, base, over, autojunk=False).get_opcodes():
        if tag != "equal":
            assert start < i1 and i2 <= end, f"命令一节之外有差异：{base[i1:i2]} -> {over[j1:j2]}"
    assert not any("{{填写}}" in ln for ln in over)
