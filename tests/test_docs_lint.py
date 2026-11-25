"""沙箱步骤 1、2：干净模板零错误；每类违规被对应规则查出；hook 模式退出码 2。"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from conftest import run_script


def lint(proj: Path, *args: str):
    return run_script(proj, "docs_lint.py", "--root", str(proj), *args)


def test_clean_template_has_no_errors(proj: Path):
    r = lint(proj)
    assert r.returncode == 0, r.stdout
    assert "错误 0" in r.stdout


def _banned_name(p: Path):
    (p / "docs/architecture/notes-final.md").write_text("# 笔记\n", encoding="utf-8")


def _bad_chars(p: Path):
    (p / "docs/architecture/Bad_Name.md").write_text("# 笔记\n", encoding="utf-8")


def _unregistered_doc(p: Path):
    (p / "docs/architecture/data-model.md").write_text("# 数据模型\n", encoding="utf-8")


def _missing_source(p: Path):
    shutil.copytree(p / "modules/_node-template", p / "modules/kernel")
    (p / "modules/kernel/research/extracted/rfc-oauth").mkdir(parents=True)
    (p / "modules/kernel/research/extracted/rfc-oauth/notes.txt").write_text("x", encoding="utf-8")


def _duplicate_adr(p: Path):
    (p / "docs/decisions/0000-use-other-format.md").write_text("# 0000\n\n- 状态：提议\n", encoding="utf-8")


def _claude_md_rewritten(p: Path):
    (p / "CLAUDE.md").write_text("# 规则\n这里另写一份规则\n", encoding="utf-8")


def _agents_md_too_long(p: Path):
    with (p / "AGENTS.md").open("a", encoding="utf-8") as f:
        f.write("".join(f"- 规则 {i}\n" for i in range(90)))


def _chat_voice_opening(p: Path):
    # 规则只看前 5 个非空行里的开场套话
    f = p / "docs/architecture/00-overview.md"
    f.write_text("好的，下面是概览。\n\n" + f.read_text(encoding="utf-8"), encoding="utf-8")


def _chat_voice_anywhere(p: Path):
    # 「我将」「我已经」在全文任意行首都算
    f = p / "docs/architecture/00-overview.md"
    f.write_text(f.read_text(encoding="utf-8") + "\n我将在下一版补充。\n", encoding="utf-8")


VIOLATIONS = [
    ("N002", _banned_name),
    ("N001", _bad_chars),
    ("I002", _unregistered_doc),
    ("T002", _missing_source),
    ("T004", _duplicate_adr),
    ("C001", _claude_md_rewritten),
    ("S001", _agents_md_too_long),
    ("S004", _chat_voice_opening),
    ("S004", _chat_voice_anywhere),
]


@pytest.mark.parametrize("code,mutate", VIOLATIONS, ids=[f"{c}-{m.__name__.strip('_')}" for c, m in VIOLATIONS])
def test_violation_is_reported(proj: Path, code: str, mutate):
    mutate(proj)
    r = lint(proj, "--strict")
    assert r.returncode == 1
    assert f" {code} " in r.stdout, r.stdout


def test_hidden_tool_cache_dirs_are_ignored(tmp_path: Path, proj: Path):
    # 用本项目修过的检查器跑种子副本：点开头的目录不当作文档（试点卡点，2026-11-24）
    import subprocess
    import sys

    from conftest import REPO

    shutil.copytree(proj / "modules/_node-template", proj / "modules/kernel")
    cache = proj / "modules/kernel/.code-review-graph"
    cache.mkdir()
    (cache / "graph.db").write_bytes(b"x")
    r = subprocess.run(
        [sys.executable, str(REPO / "src/devkit/runtime/docs_lint.py"), "--root", str(proj)],
        text=True,
        capture_output=True,
    )
    assert ".code-review-graph" not in r.stdout, r.stdout


def test_hook_mode_exits_2_with_errors_on_stderr(proj: Path):
    _claude_md_rewritten(proj)
    r = lint(proj, "--hook")
    assert r.returncode == 2
    assert "C001" in r.stderr
    assert r.stdout == ""


def test_hook_mode_is_silent_when_clean(proj: Path):
    r = lint(proj, "--hook")
    assert (r.returncode, r.stdout, r.stderr) == (0, "", "")
