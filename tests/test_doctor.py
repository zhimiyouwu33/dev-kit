"""devkit doctor：每个检查项至少一个通过例与一个失败或警告例；全部用临时目录与假 HOME。"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.core import doctor, doctor_codex, doctor_env, doctor_names
from devkit.core.doctor import FAIL, OK, WARN, Check, run_checks

REPO = Path(__file__).resolve().parents[1]


def by_name(checks: list[Check], name: str) -> Check:
    return next(c for c in checks if c.name == name)


@pytest.fixture
def proj(tmp_path: Path) -> Path:
    root = tmp_path / "project"
    dirs = (".claude", ".agents", "toolkit/generated", "toolkit/skills", "toolkit/upstream", "toolkit/agents")
    for directory in dirs:
        shutil.copytree(REPO / directory, root / directory)
    shutil.copy2(REPO / "toolkit/agents.toml", root / "toolkit/agents.toml")
    (root / "docs/agents").mkdir(parents=True)
    shutil.copy2(REPO / "docs/agents/skills.md", root / "docs/agents/skills.md")  # P5 起也是生成物
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "config", "core.hooksPath", "githooks"], cwd=root, check=True)
    return root


@pytest.fixture
def home(tmp_path: Path) -> Path:
    h = tmp_path / "home"
    h.mkdir()
    return h


def install_codex(root: Path, home: Path, trust: bool = True) -> None:
    (home / ".codex").mkdir(exist_ok=True)
    hooks = json.loads((root / "toolkit/generated/codex-hooks.json").read_text(encoding="utf-8"))
    (home / ".codex/hooks.json").write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
    shutil.copytree(root / "toolkit/generated/codex-agents", home / ".codex/agents", dirs_exist_ok=True)
    if trust:
        key = f"{home}/.codex/hooks.json"
        lines = [
            f'[hooks.state."{key}:{e}:0:0"]\ntrusted_hash = "sha256:abc"\n' for e in ("session_start", "post_tool_use")
        ]
        (home / ".codex/config.toml").write_text("\n".join(lines), encoding="utf-8")


def test_check_requires_fix_when_not_ok():
    with pytest.raises(ValueError):
        Check("x", WARN, "d")


def test_python3_pass_and_fail():
    assert doctor_env.check_python3(lambda: (3, 12, 1)).status == OK
    low = doctor_env.check_python3(lambda: (3, 11, 9))
    assert low.status == FAIL and low.fix
    assert doctor_env.check_python3(lambda: None).status == FAIL


def test_git_pass_and_fail(proj):
    got = {c.name: c.status for c in doctor_env.check_git(proj)}
    assert got == {"git": OK, "git 仓库": OK, "git 钩子路径": OK}
    subprocess.run(["git", "config", "core.hooksPath", ".git/hooks"], cwd=proj, check=True)
    assert by_name(doctor_env.check_git(proj), "git 钩子路径").status == FAIL


def test_uv_skipped_without_lock_and_fails_without_uv(proj, monkeypatch):
    assert doctor_env.check_uv(proj) == []
    (proj / "uv.lock").write_text("")
    monkeypatch.setattr(doctor_env.shutil, "which", lambda _: None)
    assert doctor_env.check_uv(proj)[0].status == FAIL


def test_uv_reports_stale_lock_and_drift(proj, monkeypatch):
    (proj / "uv.lock").write_text("")
    monkeypatch.setattr(doctor_env.shutil, "which", lambda _: "/usr/bin/uv")
    monkeypatch.setattr(doctor_env.envcheck, "lock_status", lambda r: ("stale", "旧"))
    monkeypatch.setattr(doctor_env.envcheck, "env_status", lambda r: ("drift", "漂移"))
    got = {c.name: c for c in doctor_env.check_uv(proj)}
    assert got["锁文件"].status == WARN and got["锁文件"].fix == "uv lock"
    assert got["本地环境"].status == WARN and got["本地环境"].fix == "uv sync"
    monkeypatch.setattr(doctor_env.envcheck, "lock_status", lambda r: ("ok", "好"))
    monkeypatch.setattr(doctor_env.envcheck, "env_status", lambda r: ("ok", "好"))
    assert all(c.status == OK for c in doctor_env.check_uv(proj))


def test_optional_tool_mmdc(monkeypatch):
    monkeypatch.setattr(doctor_env.shutil, "which", lambda _: "/x/mmdc")
    assert doctor_env.check_optional_tools().status == OK
    monkeypatch.setattr(doctor_env.shutil, "which", lambda _: None)
    assert doctor_env.check_optional_tools().status == WARN


def test_claude_hooks_pass_and_fail(proj):
    assert doctor.check_claude_hooks(proj).status == OK
    s = proj / ".claude/settings.json"
    data = json.loads(s.read_text(encoding="utf-8"))
    data["hooks"]["PostToolUse"][0]["hooks"][0]["command"] = "echo hi"
    s.write_text(json.dumps(data), encoding="utf-8")
    c = doctor.check_claude_hooks(proj)
    assert c.status == FAIL and "docs_lint" in c.detail
    s.unlink()
    assert doctor.check_claude_hooks(proj).status == FAIL


def test_codex_hooks_pass_missing_and_changed(proj, home):
    assert doctor_codex.check_hooks(proj, home).status == FAIL
    install_codex(proj, home)
    assert doctor_codex.check_hooks(proj, home).status == OK
    f = home / ".codex/hooks.json"
    data = json.loads(f.read_text(encoding="utf-8"))
    data["hooks"]["SessionStart"][0]["hooks"][0]["timeout"] = 99
    f.write_text(json.dumps(data), encoding="utf-8")
    c = doctor_codex.check_hooks(proj, home)
    assert c.status == FAIL and c.fix == "devkit gen --install-user --yes"


def test_codex_trust_pass_and_missing(proj, home):
    install_codex(proj, home)
    c = doctor_codex.check_trust(home)
    assert c.status == OK and "无法校验哈希" in c.detail
    (home / ".codex/config.toml").unlink()
    c = doctor_codex.check_trust(home)
    assert c.status == WARN and "/hooks" in c.fix


def test_codex_trust_uses_group_index(proj, home):
    install_codex(proj, home)
    f = home / ".codex/hooks.json"
    data = json.loads(f.read_text(encoding="utf-8"))
    data["hooks"]["PostToolUse"].insert(0, {"hooks": [{"type": "command", "command": "echo mine"}]})
    f.write_text(json.dumps(data), encoding="utf-8")
    c = doctor_codex.check_trust(home)
    assert c.status == WARN and "post_tool_use" in c.detail


def test_codex_agents_pass_and_fail(proj, home):
    install_codex(proj, home)
    assert doctor_codex.check_agents(proj, home).status == OK
    (home / ".codex/agents/devkit-tester.toml").write_text("# changed\n", encoding="utf-8")
    (home / ".codex/agents/devkit-reviewer.toml").unlink()
    c = doctor_codex.check_agents(proj, home)
    assert c.status == FAIL and "devkit-tester" in c.detail and "devkit-reviewer" in c.detail


def test_runtime_copy_pass_and_fail(proj):
    main(["vendor", "--root", str(proj)])
    assert doctor.check_runtime_copy(proj).status == OK
    (proj / "toolkit/scripts/docs_lint.py").write_text("# x\n", encoding="utf-8")
    c = doctor.check_runtime_copy(proj)
    assert c.status == FAIL and c.fix == "devkit vendor"


def test_adapters_pass_and_fail(proj):
    assert doctor.check_adapters(proj).status == OK
    (proj / ".claude/agents/devkit-tester.md").write_text("stale\n", encoding="utf-8")
    assert doctor.check_adapters(proj).status == FAIL
    (proj / "toolkit/agents.toml").unlink()
    assert doctor.check_adapters(proj).status == WARN


def test_manifest_old_missing_current(proj):
    assert doctor.check_manifest(proj, "0.2.0").status == WARN
    m = proj / ".devkit/manifest.json"
    m.parent.mkdir()
    m.write_text(json.dumps({"devkit_version": "0.1.0.dev0"}), encoding="utf-8")
    c = doctor.check_manifest(proj, "0.2.0")
    assert c.status == WARN and "upgrade --dry-run" in c.fix
    assert doctor.check_manifest(proj, "0.1.0.dev0").status == OK


def test_names_pass_and_collisions(proj, home):
    assert doctor_names.check_names(proj, home).status == OK
    (home / ".claude/agents").mkdir(parents=True)
    (home / ".claude/agents/devkit-tester.md").write_text("# devkit-agent-form=1\n", encoding="utf-8")
    assert doctor_names.check_names(proj, home).status == OK  # devkit 自己装的不算
    (home / ".claude/agents/devkit-reviewer.md").write_text("mine\n", encoding="utf-8")
    (home / ".agents/skills/devkit-split").mkdir(parents=True)
    (home / ".codex/agents").mkdir(parents=True)
    (home / ".codex/agents/x.toml").write_text('name = "devkit-doc-keeper"\n', encoding="utf-8")
    c = doctor_names.check_names(proj, home)
    assert c.status == WARN
    for n in ("devkit-reviewer", "devkit-split", "devkit-doc-keeper"):
        assert n in c.detail


def test_run_checks_all_ok_with_injection(proj, home, monkeypatch):
    main(["vendor", "--root", str(proj)])
    install_codex(proj, home)
    m = proj / ".devkit/manifest.json"
    m.parent.mkdir()
    m.write_text(json.dumps({"devkit_version": "0.1.0"}), encoding="utf-8")
    monkeypatch.setattr(doctor_env.shutil, "which", lambda _: "/x")
    layers = {
        "config": {},
        "layers": [{"name": {"type": "user", "file": str(home / ".codex/config.toml")}, "config": {}}],
    }
    monkeypatch.setattr(doctor.project_roles, "state", lambda *a, **kw: (layers, []))
    monkeypatch.setattr(doctor, "check_program", lambda: Check("CLI 安装身份", OK, "已核测试槽"))
    checks = run_checks(proj, home, explicit_home=home, python_probe=lambda: (3, 13, 0), installed_version="0.1.0")
    assert [c.status for c in checks if c.status != OK] == []
    assert len(checks) == 14


def test_cli_output_and_exit_codes(proj, home, capsys):
    assert main(["doctor", "--root", str(proj), "--home", str(home)]) == 1
    out = capsys.readouterr().out
    assert "失败 Codex 用户级 hooks：" in out
    assert "    修复：devkit gen --install-user --yes" in out
    assert out.strip().splitlines()[-1].startswith("共 ")


def _lang_manifest(root: Path, lang: str | None) -> None:
    (root / ".devkit").mkdir(exist_ok=True)
    opts = {"name": "x"} if lang is None else {"name": "x", "lang": lang, "slug": "x"}
    (root / ".devkit/manifest.json").write_text(json.dumps({"options": opts}), encoding="utf-8")


def test_lang_python_checks(proj, monkeypatch):
    assert doctor_env.check_lang_python(proj) == []  # 没有清单
    _lang_manifest(proj, None)
    assert doctor_env.check_lang_python(proj) == []  # 没选语言
    _lang_manifest(proj, "python")
    monkeypatch.setattr(doctor_env.shutil, "which", lambda _: None)
    got = {c.name: c for c in doctor_env.check_lang_python(proj)}
    assert got["Python 根项目"].status == FAIL and got["uv（Python 模板）"].status == FAIL
    (proj / "pyproject.toml").write_text("", encoding="utf-8")
    monkeypatch.setattr(doctor_env.shutil, "which", lambda _: "/usr/bin/uv")
    assert all(c.status == OK for c in doctor_env.check_lang_python(proj))


def test_lang_node_checks(proj, monkeypatch):
    assert doctor_env.check_lang_node(proj) == []  # 没有清单
    _lang_manifest(proj, "node")
    monkeypatch.setattr(doctor_env.shutil, "which", lambda _: None)
    assert [c.status for c in doctor_env.check_lang_node(proj)] == [FAIL, FAIL, FAIL]
    (proj / "package.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(doctor_env.shutil, "which", lambda _: "/usr/bin/x")
    monkeypatch.setattr(doctor_env, "_node_major", lambda _: 22)
    got = {c.name: c for c in doctor_env.check_lang_node(proj)}
    assert got["node（Node 模板）"].status == FAIL and "22" in got["node（Node 模板）"].detail
    assert got["Node 根项目"].status == OK and got["npm（Node 模板）"].status == OK
    monkeypatch.setattr(doctor_env, "_node_major", lambda _: 24)
    assert all(c.status == OK for c in doctor_env.check_lang_node(proj))


def test_skill_bundle_reports_auxiliary_files_and_real_policy(tmp_path):
    rows = []
    for scope in ("project", "user"):
        base = tmp_path / scope
        (base / "agents").mkdir(parents=True)
        (base / "SKILL.md").write_text("same")
        (base / "reference.md").write_text(scope)
        rows.append({"scope": scope, "path": str(base / "SKILL.md")})
    (tmp_path / "project/agents/openai.yaml").write_text("policy:\n  allow_implicit_invocation: false\n")
    detail = doctor_names._bundle_details(rows)
    assert "共有文件有差异 reference.md" in detail
    assert "project 独有/部分副本包含 agents/openai.yaml" in detail
    assert "project 禁止、user 未声明" in detail
