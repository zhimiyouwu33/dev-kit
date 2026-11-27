"""devkit docs：命令参考生成、过期检查，以及模板里的说明书（Phase 2 P6）。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from devkit.cli import build_parser, main
from devkit.core import docs

MANUAL = ("quickstart.md", "how-to.md", "reference.md", "explanation.md")


@pytest.fixture(scope="module")
def proj(tmp_path_factory) -> Path:
    d = tmp_path_factory.mktemp("docs") / "demo"
    assert main(["init", str(d), "--name", "示例项目"]) == 0
    return d


def test_render_is_stable():
    assert docs.render_commands() == docs.render_commands()


def test_intake_verify_usage_matches_accepted_forms():
    parser = build_parser()
    prefix = ["intake", "verify"]
    assert parser.parse_args([*prefix, "receipt-id", "--output", "original"]).source == "receipt-id"
    assert parser.parse_args([*prefix, "--legacy", "archive"]).legacy == Path("archive")
    for invalid in ([], ["receipt-id", "--legacy", "archive"]):
        with pytest.raises(SystemExit) as exc:
            parser.parse_args([*prefix, *invalid])
        assert exc.value.code == 2
    assert "(source [--output OUTPUT] [--owner OWNER] | --legacy ARCHIVE/SHA)" in docs.render_commands()


def test_every_subcommand_has_a_section():
    text = docs.render_commands()
    parser = build_parser()
    names = next(a for a in parser._actions if hasattr(a, "choices") and a.choices).choices
    assert "docs" in names and "skill" in names
    for name in names:
        assert f"## devkit {name}\n" in text
    for action in ("list", "new", "enable", "disable", "remove"):
        assert f"### devkit skill {action}\n" in text
    assert "由 devkit docs 生成" in text


def test_check_detects_stale(tmp_path, capsys):
    out = tmp_path / "cmds.md"
    assert main(["docs", "--root", str(tmp_path), "--out", str(out), "--check"]) == 1
    assert main(["docs", "--root", str(tmp_path), "--out", str(out)]) == 0
    assert main(["docs", "--root", str(tmp_path), "--out", str(out), "--check"]) == 0
    out.write_text(out.read_text(encoding="utf-8") + "手改\n", encoding="utf-8")
    assert main(["docs", "--root", str(tmp_path), "--out", str(out), "--check"]) == 1
    assert "已过期" in capsys.readouterr().err
    assert out.read_text(encoding="utf-8").endswith("手改\n")  # --check 不写文件


def test_default_out_under_root(tmp_path):
    assert main(["docs", "--root", str(tmp_path)]) == 0
    assert (tmp_path / docs.DEFAULT_OUT).is_file()


def test_init_has_manual_and_guide(proj):
    for name in MANUAL:
        assert (proj / "docs/manual" / name).is_file(), name
    assert (proj / "docs/agents/guide.md").is_file()
    assert (proj / "docs/agents/devkit-commands.md").is_file()
    r = subprocess.run(
        [sys.executable, "toolkit/scripts/docs_lint.py", "--strict"], cwd=proj, text=True, capture_output=True
    )
    assert r.returncode == 0, r.stdout + r.stderr


def test_manual_skill_generated_for_both(proj):
    claude = (proj / ".claude/skills/devkit-manual/SKILL.md").read_text(encoding="utf-8")
    assert "model: sonnet" in claude and "effort: medium" in claude
    assert "disable-model-invocation" not in claude
    assert (proj / ".agents/skills/devkit-manual/SKILL.md").is_file()


def test_repo_command_reference_is_fresh():
    assert main(["docs", "--check"]) == 0
