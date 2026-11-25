"""沙箱步骤 5、6：适配生成器能发现过期；提交前检查拦截违规提交。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import git, run_script
from test_skills import adopt_source

# 用户已信任的 hook 定义：键、值、顺序都不能变，否则要重新信任
TRUSTED_HOOKS = (
    '{"SessionStart":[{"hooks":[{"type":"command","timeout":10,"statusMessage":"devkit 会话简报","command":'
    '": devkit-hook-form=1; top=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; '
    '[ -f \\"$top/toolkit/scripts/session_brief.py\\" ] || exit 0; '
    'exec python3 \\"$top/toolkit/scripts/session_brief.py\\""}]}],'
    '"PostToolUse":[{"hooks":[{"type":"command","timeout":30,"statusMessage":"devkit 文档检查","command":'
    '": devkit-hook-form=1; top=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; '
    '[ -f \\"$top/toolkit/scripts/docs_lint.py\\" ] || exit 0; '
    'exec python3 \\"$top/toolkit/scripts/docs_lint.py\\" --hook"}],"matcher":"apply_patch|Bash"}]}'
)


@pytest.fixture(autouse=True)
def _seed_with_source(proj: Path) -> None:
    """种子的 agents.toml 还没有 source 字段：本文件的断言按 devkit 来源（带前缀）检查。"""
    adopt_source(proj)


def test_generated_adapters_are_current(proj: Path):
    # 种子里的旧适配不带前缀：先迁移，再检查
    assert (proj / ".claude/skills/diagram/SKILL.md").exists()
    r = run_script(proj, "gen_adapters.py")
    assert r.returncode == 0, r.stderr
    r = run_script(proj, "gen_adapters.py", "--check")
    assert r.returncode == 0, r.stdout + r.stderr
    assert not (proj / ".claude/skills/diagram").exists()
    assert not (proj / ".agents/skills/diagram").exists()
    assert not (proj / ".claude/agents/reviewer.md").exists()
    assert (proj / ".claude/skills/devkit-diagram/SKILL.md").exists()
    assert (proj / ".agents/skills/devkit-diagram/SKILL.md").exists()
    assert (proj / ".claude/agents/devkit-reviewer.md").exists()
    assert (proj / "toolkit/generated/codex-agents/devkit-reviewer.toml").exists()
    # 旧版原样复制、不带标记的技能资料也随迁移删除（与源文件逐字节相同）
    assert not (proj / ".claude/skills/select-tech").exists()
    assert not (proj / ".agents/skills/select-tech").exists()
    assert (proj / ".claude/skills/devkit-select-tech/assets/criteria.md").exists()


def test_migration_keeps_unmarked_files(proj: Path):
    mine = proj / ".claude/skills/my-own/SKILL.md"
    mine.parent.mkdir(parents=True)
    mine.write_text("自己写的技能\n", encoding="utf-8")
    edited = proj / ".claude/skills/select-tech/assets/criteria.md"
    edited.write_text("用户改过的资料\n", encoding="utf-8")  # 与源文件不同：不能证明是生成物，保留
    assert run_script(proj, "gen_adapters.py").returncode == 0
    assert mine.exists()
    assert edited.exists()


def test_check_reports_legacy_as_extra(proj: Path):
    r = run_script(proj, "gen_adapters.py", "--check")
    assert r.returncode != 0
    assert "（多余）" in r.stderr


def test_codex_hooks_definition_is_exact(proj: Path):
    assert run_script(proj, "gen_adapters.py").returncode == 0
    got = json.loads((proj / "toolkit/generated/codex-hooks.json").read_text(encoding="utf-8"))
    assert got == json.loads(TRUSTED_HOOKS)
    assert json.dumps(got, separators=(",", ":"), ensure_ascii=False) == TRUSTED_HOOKS


def test_check_detects_stale_adapter_after_source_edit(proj: Path):
    assert run_script(proj, "gen_adapters.py").returncode == 0
    skill = proj / "toolkit/skills/diagram/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "\n补充一行。\n", encoding="utf-8")
    r = run_script(proj, "gen_adapters.py", "--check")
    assert r.returncode != 0
    r = run_script(proj, "gen_adapters.py")
    assert r.returncode == 0, r.stderr
    assert run_script(proj, "gen_adapters.py", "--check").returncode == 0


def test_pre_commit_blocks_violation(repo: Path):
    assert run_script(repo, "gen_adapters.py").returncode == 0
    git(repo, "config", "core.hooksPath", "githooks")
    (repo / "CLAUDE.md").write_text("# 另一份规则\n", encoding="utf-8")
    git(repo, "add", "-A")
    r = git(repo, "commit", "-q", "-m", "docs: break rule", check=False)
    assert r.returncode != 0
    assert "C001" in r.stdout + r.stderr


def test_pre_commit_allows_clean_commit(repo: Path):
    assert run_script(repo, "gen_adapters.py").returncode == 0
    git(repo, "config", "core.hooksPath", "githooks")
    (repo / "README.md").write_text((repo / "README.md").read_text(encoding="utf-8") + "\n补充。\n", encoding="utf-8")
    git(repo, "add", "-A")
    r = git(repo, "commit", "-q", "-m", "docs: update readme", check=False)
    assert r.returncode == 0, r.stdout + r.stderr
