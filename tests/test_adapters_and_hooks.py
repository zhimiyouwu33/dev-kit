"""沙箱步骤 5、6：适配生成器能发现过期；提交前检查拦截违规提交。"""

from __future__ import annotations

from pathlib import Path

from conftest import git, run_script


def test_generated_adapters_are_current(proj: Path):
    r = run_script(proj, "gen_adapters.py", "--check")
    assert r.returncode == 0, r.stdout + r.stderr


def test_check_detects_stale_adapter_after_source_edit(proj: Path):
    skill = proj / "toolkit/skills/diagram/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "\n补充一行。\n", encoding="utf-8")
    r = run_script(proj, "gen_adapters.py", "--check")
    assert r.returncode != 0
    r = run_script(proj, "gen_adapters.py")
    assert r.returncode == 0, r.stderr
    assert run_script(proj, "gen_adapters.py", "--check").returncode == 0


def test_pre_commit_blocks_violation(repo: Path):
    git(repo, "config", "core.hooksPath", "githooks")
    (repo / "CLAUDE.md").write_text("# 另一份规则\n", encoding="utf-8")
    git(repo, "add", "-A")
    r = git(repo, "commit", "-q", "-m", "docs: break rule", check=False)
    assert r.returncode != 0
    assert "C001" in r.stdout + r.stderr


def test_pre_commit_allows_clean_commit(repo: Path):
    git(repo, "config", "core.hooksPath", "githooks")
    (repo / "README.md").write_text((repo / "README.md").read_text(encoding="utf-8") + "\n补充。\n", encoding="utf-8")
    git(repo, "add", "-A")
    r = git(repo, "commit", "-q", "-m", "docs: update readme", check=False)
    assert r.returncode == 0, r.stdout + r.stderr
