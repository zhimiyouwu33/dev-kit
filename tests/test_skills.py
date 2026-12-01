"""技能来源、启停、手动技能的 Codex 策略、清单文档，以及 devkit skill 命令（Phase 2 P5）。"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from conftest import run_script

from devkit.cli import main

INDEX_ROW = "| docs/agents/ | Agent 说明书 | 想看技能清单时 | 有效 | 2026-11-24 |\n"
YAML = "policy:\n  allow_implicit_invocation: false\n"


def adopt_source(proj: Path) -> None:
    """种子的 agents.toml 还没有 source：按本仓库的写法给每个条目标 devkit 来源，并登记 docs/agents/。"""
    p = proj / "toolkit/agents.toml"
    text = re.sub(
        r"^(\[(?:skills|subagents)\.[^\]]+\]\n)", r'\1source = "devkit"\n', p.read_text(encoding="utf-8"), flags=re.M
    )
    p.write_text(text, encoding="utf-8")
    idx = proj / "docs/INDEX.md"
    idx.write_text(
        idx.read_text(encoding="utf-8").replace("| docs/STYLE.md", INDEX_ROW + "| docs/STYLE.md", 1), encoding="utf-8"
    )


def gen(proj: Path, *args: str):
    return run_script(proj, "gen_adapters.py", *args)


def devkit(proj: Path, *args: str) -> int:
    return main(["skill", "--root", str(proj), *args])


def toml(proj: Path) -> str:
    return (proj / "toolkit/agents.toml").read_text(encoding="utf-8")


def test_source_decides_prefix(proj: Path):
    adopt_source(proj)
    assert devkit(proj, "new", "mine") == 0
    assert (proj / ".claude/skills/mine/SKILL.md").exists()
    assert (proj / ".agents/skills/mine/SKILL.md").exists()
    assert not (proj / ".claude/skills/devkit-mine").exists()
    assert (proj / ".claude/skills/devkit-diagram/SKILL.md").exists()
    assert "name: mine\n" in (proj / ".claude/skills/mine/SKILL.md").read_text(encoding="utf-8")
    assert gen(proj, "--check").returncode == 0


def test_missing_source_means_project(proj: Path):
    assert gen(proj).returncode == 0
    assert (proj / ".claude/skills/diagram/SKILL.md").exists()
    assert not (proj / ".claude/skills/devkit-diagram").exists()
    assert (proj / ".claude/agents/reviewer.md").exists()


def test_disabled_not_generated_and_old_output_removed(proj: Path):
    adopt_source(proj)
    assert gen(proj).returncode == 0
    assert (proj / ".claude/skills/devkit-split/SKILL.md").exists()
    assert devkit(proj, "disable", "split") == 0
    for base in (".claude/skills", ".agents/skills"):
        assert not (proj / base / "devkit-split").exists()
    assert (proj / "toolkit/skills/split/SKILL.md").exists()
    assert "devkit-split" not in (proj / "docs/agents/skills.md").read_text(encoding="utf-8")
    assert gen(proj, "--check").returncode == 0


def test_disabled_subagent_output_removed(proj: Path):
    adopt_source(proj)
    assert gen(proj).returncode == 0
    p = proj / "toolkit/agents.toml"
    p.write_text(
        p.read_text(encoding="utf-8").replace("[subagents.tester]\n", "[subagents.tester]\nenabled = false\n"),
        encoding="utf-8",
    )
    assert gen(proj).returncode == 0
    assert not (proj / ".claude/agents/devkit-tester.md").exists()
    assert not (proj / "toolkit/generated/codex-agents/devkit-tester.toml").exists()
    assert (proj / ".claude/agents/devkit-reviewer.md").exists()


def test_disabled_project_skill_removes_openai_yaml(proj: Path):
    adopt_source(proj)
    assert devkit(proj, "new", "mine", "--manual") == 0
    yaml = proj / ".agents/skills/mine/agents/openai.yaml"
    assert yaml.read_text(encoding="utf-8") == YAML
    assert devkit(proj, "disable", "mine") == 0
    assert not (proj / ".agents/skills/mine").exists()
    assert not (proj / ".claude/skills/mine").exists()


def test_manual_has_openai_yaml_auto_does_not(proj: Path):
    adopt_source(proj)
    assert gen(proj).returncode == 0
    assert (proj / ".agents/skills/devkit-split/agents/openai.yaml").read_text(encoding="utf-8") == YAML
    assert not (proj / ".agents/skills/devkit-diagram/agents").exists()
    assert not (proj / ".claude/skills/devkit-split/agents").exists()
    assert "disable-model-invocation: true" in (proj / ".claude/skills/devkit-split/SKILL.md").read_text(
        encoding="utf-8"
    )


def test_skills_doc_content_and_check(proj: Path):
    adopt_source(proj)
    assert gen(proj).returncode == 0
    doc = proj / "docs/agents/skills.md"
    text = doc.read_text(encoding="utf-8")
    assert text.startswith("# ")
    assert "devkit gen 生成，不要手改" in text
    assert "| 名字 | 来源 | 触发 | 档位 | Claude 用法 | Codex 用法 | 说明 |" in text
    assert re.search(r"\| devkit-split \| devkit \| 只许手动 \| deep \| /devkit-split \| \$devkit-split \|", text)
    assert re.search(r"\| devkit-diagram \| devkit \| 自动 \| light \|", text)
    assert "| devkit-reviewer | devkit | deep |" in text
    assert gen(proj, "--check").returncode == 0
    doc.write_text(text + "手改\n", encoding="utf-8")
    assert gen(proj, "--check").returncode != 0


def test_new_validates_and_writes_entry(proj: Path, capsys):
    adopt_source(proj)
    before = toml(proj)
    for bad in ("Bad", "a_b", "devkit-x", "split"):
        assert devkit(proj, "new", bad) == 1
    assert toml(proj) == before
    assert devkit(proj, "new", "my-skill-2", "--manual", "--tier", "deep", "--description", "做某事") == 0
    assert toml(proj).startswith(before.rstrip("\n").split("\n[subagents")[0].split("# ----------")[0])
    skill = (proj / "toolkit/skills/my-skill-2/SKILL.md").read_text(encoding="utf-8")
    assert skill.startswith("---\nname: my-skill-2\ndescription: 做某事\n---\n")
    assert '[skills.my-skill-2]\nsource = "project"\ntier = "deep"\ninvoke = "manual"\n' in toml(proj)
    assert "# ---------- 子 Agent" in toml(proj)
    assert (proj / ".agents/skills/my-skill-2/agents/openai.yaml").exists()
    capsys.readouterr()
    assert devkit(proj, "list") == 0
    out = capsys.readouterr().out
    assert "my-skill-2" in out and "/devkit-split" in out and "$my-skill-2" in out


def test_remove_refuses_devkit_and_deletes_project(proj: Path):
    adopt_source(proj)
    assert devkit(proj, "new", "mine") == 0
    before = toml(proj)
    assert devkit(proj, "remove", "split") == 1
    assert (proj / "toolkit/skills/split/SKILL.md").exists()
    assert devkit(proj, "remove", "nope") == 1
    assert devkit(proj, "remove", "mine") == 0
    assert "[skills.mine]" not in toml(proj)
    assert not (proj / "toolkit/skills/mine").exists()
    assert not (proj / ".claude/skills/mine").exists()
    assert not (proj / ".agents/skills/mine").exists()
    assert toml(proj) == before.replace('\n[skills.mine]\nsource = "project"\ntier = "standard"\ninvoke = "auto"\n', "")
    assert gen(proj, "--check").returncode == 0


def test_enable_disable_roundtrip_keeps_toml(proj: Path):
    adopt_source(proj)
    before = toml(proj)
    assert devkit(proj, "disable", "diagram") == 0
    assert "enabled = false" in toml(proj)
    assert devkit(proj, "disable", "diagram") == 0
    assert toml(proj).count("enabled = false") == 1
    assert devkit(proj, "enable", "diagram") == 0
    assert toml(proj) == before
    assert (proj / ".claude/skills/devkit-diagram/SKILL.md").exists()


def test_prefixed_name_is_accepted(tmp_path):
    # 列表里显示的是带前缀的生成名，命令也应接受它
    import subprocess
    import sys

    root = tmp_path / "p"
    assert (
        subprocess.run(
            [sys.executable, "-m", "devkit", "init", str(root), "--name", "x"], capture_output=True
        ).returncode
        == 0
    )
    r = subprocess.run(
        [sys.executable, "-m", "devkit", "skill", "remove", "devkit-split", "--root", str(root)],
        capture_output=True,
        text=True,
    )
    assert r.returncode != 0 and "不能删除" in r.stderr
    r = subprocess.run(
        [sys.executable, "-m", "devkit", "skill", "disable", "devkit-diagram", "--root", str(root)],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert not (root / ".claude/skills/devkit-diagram").exists()


@pytest.mark.parametrize("name", ["requirements-triage", "requirements-tree"])
def test_read_builtin_without_project_uses_only_packaged_source(name, tmp_path, monkeypatch, capsys):
    from devkit.commands import skill
    from devkit.core.templates import BASE_ROOT

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(skill, "find_root", lambda: pytest.fail("读取包内方法误查项目"))
    assert main(["skill", "read-builtin", name]) == 0
    assert capsys.readouterr().out == (BASE_ROOT / "toolkit" / "skills" / name / "SKILL.md").read_text()
    for unsupported in ("mine", "../kickoff", "kickoff"):
        with pytest.raises(SystemExit) as error:
            main(["skill", "read-builtin", unsupported])
        assert error.value.code == 2
    assert list(tmp_path.iterdir()) == []
