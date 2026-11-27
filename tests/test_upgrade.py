import hashlib
import json
import shutil
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.commands import upgrade as cmd
from devkit.core.merge import merge3
from devkit.core.upgrade import apply_upgrade, plan_upgrade
from devkit.core.upgrade_plan import select_migrations

PKG_TPL = Path(__file__).resolve().parents[1] / "src" / "devkit" / "templates" / "project"
NAMING = "docs/NAMING.md"
HOOK = "githooks/pre-commit"


@pytest.fixture(scope="module")
def base_proj(tmp_path_factory):
    d = tmp_path_factory.mktemp("up") / "demo"
    assert main(["init", str(d), "--name", "示例"]) == 0
    return d


@pytest.fixture
def proj(base_proj, tmp_path):
    d = tmp_path / "demo"
    shutil.copytree(base_proj, d)
    return d


@pytest.fixture
def tpl(tmp_path):
    d = tmp_path / "newtpl"
    shutil.copytree(PKG_TPL, d)
    return d


def edit(root, rel, fn):
    p = root / rel
    p.write_text(fn(p.read_text(encoding="utf-8")), encoding="utf-8")


def tree_hash(root):
    h = hashlib.sha256()
    for f in sorted(root.rglob("*")):
        if f.is_file() and ".git" not in f.relative_to(root).parts:
            h.update(f.relative_to(root).as_posix().encode() + f.read_bytes())
    return h.hexdigest()


def manifest(root):
    return json.loads((root / ".devkit/manifest.json").read_text(encoding="utf-8"))


def up(proj, tpl, **kw):
    plan = plan_upgrade(proj, template_dir=tpl, new_version="0.2.0", **kw)
    return plan, apply_upgrade(plan)


def test_failed_post_upgrade_check_reaches_cli(proj, capsys):
    index = proj / "docs/INDEX.md"
    original = index.read_bytes()
    index.write_bytes(original + b"\n| docs/missing-document.md | missing | review | current | 2026-11-27 |\n")
    assert main(["upgrade", "--root", str(proj)]) == 1
    assert "docs_lint" in capsys.readouterr().out
    index.write_bytes(original)
    assert main(["upgrade", "--root", str(proj)]) == 0


def test_merge3():
    out, n = merge3(b"a\nb\nc\nX\n", b"a\nb\nc\n", b"Z\na\nb\nc\n")
    assert n == 0 and out == b"Z\na\nb\nc\nX\n"
    out, n = merge3(b"1\n", b"0\n", b"2\n")
    assert n == 1 and "<<<<<<< 当前".encode() in out and ">>>>>>> 新版".encode() in out


def test_no_change_upgrade(proj, capsys):
    before = tree_hash(proj)
    assert main(["upgrade", "--root", str(proj)]) == 0
    assert "无变化" in capsys.readouterr().out
    assert tree_hash(proj) == before


def test_managed_unchanged_overwritten(proj, tpl):
    edit(tpl, HOOK, lambda t: t + "echo new\n")
    plan, res = up(proj, tpl)
    assert (proj / HOOK).read_text(encoding="utf-8").endswith("echo new\n")
    assert not res.manual
    assert manifest(proj)["files"][HOOK]["sha256"] == hashlib.sha256((proj / HOOK).read_bytes()).hexdigest()


def test_managed_modified_gets_new(proj, tpl):
    edit(tpl, HOOK, lambda t: t + "echo new\n")
    edit(proj, HOOK, lambda t: t + "echo mine\n")
    mine = (proj / HOOK).read_bytes()
    old_rec = manifest(proj)["files"][HOOK]["sha256"]
    _, res = up(proj, tpl)
    assert res.manual
    assert (proj / HOOK).read_bytes() == mine
    assert (proj / (HOOK + ".new")).read_text(encoding="utf-8").endswith("echo new\n")
    assert manifest(proj)["files"][HOOK]["sha256"] == old_rec


def test_modified_and_template_unchanged_untouched(proj, tpl):
    edit(proj, HOOK, lambda t: t + "echo mine\n")
    _, res = up(proj, tpl)
    assert not res.manual and not (proj / (HOOK + ".new")).exists()
    assert "echo mine" in (proj / HOOK).read_text(encoding="utf-8")


def test_merge_clean(proj, tpl):
    edit(tpl, NAMING, lambda t: "新版第一行\n" + t)
    edit(proj, NAMING, lambda t: t + "\n我的扩展\n")
    old_base = (proj / ".devkit/base" / NAMING).read_bytes()
    _, res = up(proj, tpl)
    text = (proj / NAMING).read_text(encoding="utf-8")
    assert text.startswith("新版第一行\n") and text.endswith("我的扩展\n")
    assert not res.manual and not (proj / (NAMING + ".merge")).exists()
    new_base = (proj / ".devkit/base" / NAMING).read_bytes()
    assert new_base == (tpl / NAMING).read_bytes() and new_base != old_base
    # 合并后仍记为「用户改过」，下次升级不会被覆盖
    assert manifest(proj)["files"][NAMING]["sha256"] == hashlib.sha256(new_base).hexdigest()
    assert manifest(proj)["files"][NAMING]["sha256"] != hashlib.sha256(text.encode()).hexdigest()


def test_merge_conflict(proj, tpl):
    first = lambda t, s: s + t.split("\n", 1)[1]  # noqa: E731
    edit(tpl, NAMING, lambda t: first(t, "新版标题\n"))
    edit(proj, NAMING, lambda t: first(t, "我的标题\n"))
    mine = (proj / NAMING).read_bytes()
    base = (proj / ".devkit/base" / NAMING).read_bytes()
    _, res = up(proj, tpl)
    assert res.manual
    assert (proj / NAMING).read_bytes() == mine
    assert "<<<<<<< 当前".encode() in (proj / (NAMING + ".merge")).read_bytes()
    assert (proj / ".devkit/base" / NAMING).read_bytes() == base


def test_scaffold_never_touched(proj, tpl):
    edit(tpl, "AGENTS.md", lambda t: t + "新版内容\n")
    edit(proj, "docs/INDEX.md", lambda t: t + "我的\n")
    edit(tpl, "docs/INDEX.md", lambda t: t + "新版\n")
    before = {r: (proj / r).read_bytes() for r in ("AGENTS.md", "docs/INDEX.md")}
    up(proj, tpl)
    assert {r: (proj / r).read_bytes() for r in before} == before


def test_new_files_created(proj, tpl):
    (tpl / "githooks/extra.sh").write_text("echo hi\n", encoding="utf-8")
    (tpl / "docs/extra.md").write_text("# extra\n", encoding="utf-8")
    up(proj, tpl)
    assert (proj / "githooks/extra.sh").is_file() and (proj / "docs/extra.md").is_file()
    files = manifest(proj)["files"]
    assert files["githooks/extra.sh"]["class"] == "managed" and files["docs/extra.md"]["class"] == "scaffold"


def test_removed_managed_files(proj, tpl):
    files = manifest(proj)
    for name, extra in (("old.sh", ""), ("old2.sh", "mine\n")):
        rel = f"githooks/{name}"
        (proj / rel).write_text("echo old\n", encoding="utf-8")
        files["files"][rel] = {"class": "managed", "sha256": hashlib.sha256(b"echo old\n").hexdigest()}
        (proj / rel).write_text("echo old\n" + extra, encoding="utf-8")
    (proj / ".devkit/manifest.json").write_text(json.dumps(files), encoding="utf-8")
    up(proj, tpl)
    assert not (proj / "githooks/old.sh").exists()
    assert (proj / "githooks/old2.sh").is_file()
    assert "githooks/old2.sh" in manifest(proj)["files"] and "githooks/old.sh" not in manifest(proj)["files"]


def test_dry_run_changes_nothing(proj, tpl, monkeypatch, capsys):
    edit(tpl, HOOK, lambda t: t + "echo new\n")
    edit(tpl, NAMING, lambda t: "新版第一行\n" + t)
    monkeypatch.setattr(cmd, "plan_upgrade", lambda root: plan_upgrade(root, template_dir=tpl, new_version="0.2.0"))
    before = tree_hash(proj)
    assert main(["upgrade", "--root", str(proj), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert HOOK in out and NAMING in out and "共 " in out
    assert tree_hash(proj) == before
    assert not (proj / ".devkit/backup").exists()


def test_cli_returns_1_on_manual(proj, tpl, monkeypatch):
    edit(tpl, HOOK, lambda t: t + "echo new\n")
    edit(proj, HOOK, lambda t: t + "echo mine\n")
    monkeypatch.setattr(cmd, "plan_upgrade", lambda root: plan_upgrade(root, template_dir=tpl, new_version="0.2.0"))
    assert main(["upgrade", "--root", str(proj)]) == 1


def test_backup_and_manifest(proj, tpl):
    edit(tpl, HOOK, lambda t: t + "echo new\n")
    old = (proj / HOOK).read_bytes()
    _, res = up(proj, tpl)
    assert res.backup and (res.backup / HOOK).read_bytes() == old
    data = manifest(proj)
    assert data["template_version"] == data["devkit_version"] == "0.2.0"
    assert data["options"] == {"name": "示例"} and data["created"]
    assert res.checks_ok, res.lines


def test_alpha_upgrade_stops_before_stable_migrations():
    versions = ["0.2.0.dev1", "0.2.0a1", "0.2.0a2", "0.2.0a10", "0.2.0"]
    steps = [("0.1.0", version, lambda root: None) for version in reversed(versions)]
    assert [step[1] for step in select_migrations(steps, "0.2.0a1", "0.2.0a10")] == versions[2:4]


def test_migration_runs_once_in_range(proj, tpl):
    calls = []
    migs = [
        ("0.0.1", "0.1.0.dev0", lambda r: calls.append("old")),  # 早于当前版本，不执行
        ("0.1.0", "0.2.0", lambda r: (r / "migrated.txt").write_text("ok")),
        ("0.2.0", "0.3.0", lambda r: calls.append("future")),  # 晚于目标版本
    ]
    plan = plan_upgrade(proj, template_dir=tpl, new_version="0.2.0", migrations=migs)
    assert [m[1] for m in plan.migrations] == ["0.2.0"]
    res = apply_upgrade(plan)
    assert (proj / "migrated.txt").read_text() == "ok" and calls == []
    assert any("迁移" in line for line in res.lines)
    plan2 = plan_upgrade(proj, template_dir=tpl, new_version="0.2.0", migrations=migs)
    assert plan2.migrations == []


def test_lang_overlay_upgrade(tmp_path, monkeypatch):
    from test_templates import make_overlay

    from devkit.core import templates

    lang_root = make_overlay(tmp_path / "lang")
    monkeypatch.setattr(templates, "LANG_ROOT", lang_root)
    d = tmp_path / "demo"
    assert main(["init", str(d), "--name", "n", "--lang", "fake"]) == 0
    # 用户改了 scaffold 与 merge 两类叠加文件，叠加层的 merge 文件随后有新版
    (d / "pyproject.toml").write_text("mine\n", encoding="utf-8")
    (d / "biome.json").write_text('{"v": 1}\n{"mine": 1}\n', encoding="utf-8")
    (lang_root / "fake/biome.json").write_text('{"v": 2}\n{"v": 1}\n', encoding="utf-8")
    plan = plan_upgrade(d, lang_root=lang_root)
    kinds = {a.rel: a.kind for a in plan.actions}
    assert kinds["biome.json"] in ("merge", "conflict")
    assert kinds.get("pyproject.toml", "same") == "same"
    apply_upgrade(plan)
    assert (d / "pyproject.toml").read_text(encoding="utf-8") == "mine\n"
    assert '{"mine": 1}' in (d / "biome.json").read_text(encoding="utf-8")


def test_engineering_rule_upgrade_preserves_project_conflict(proj, tpl):
    rule = "docs/engineering.md"
    edit(proj, rule, lambda text: text.replace("ENG-3 推荐", "ENG-3 项目约定"))
    edit(tpl, rule, lambda text: text.replace("ENG-3 推荐", "ENG-3 废止，由 ENG-4 替代"))
    current = (proj / rule).read_bytes()
    before = tree_hash(proj)
    planned = plan_upgrade(proj, template_dir=tpl)
    assert tree_hash(proj) == before
    assert [(a.rel, a.kind) for a in planned.actions if a.kind == "conflict"] == [(rule, "conflict")]
    assert apply_upgrade(planned).manual
    assert (proj / rule).read_bytes() == current
    assert "由 ENG-4 替代" in (proj / (rule + ".merge")).read_text()


@pytest.mark.parametrize("parent", [False, True])
def test_register_new_manuals_without_replacing_index(proj, tpl, parent):
    index = proj / "docs/INDEX.md"
    names = ("docs/manual/update.md", "docs/manual/continuity.md")
    # Exercise a pre-followup manifest even after the new manuals are part of the shipping baseline.
    m = manifest(proj)
    for name in names:
        (proj / name).unlink(missing_ok=True)
        m["files"].pop(name, None)
    (proj / ".devkit/manifest.json").write_text(json.dumps(m))
    index.write_text(
        "".join(row for row in index.read_text().splitlines(keepends=True) if not any(n in row for n in names))
    )
    extra = "| docs/manual/ | 项目自管手册 | 查手册 | 有效 | 2026-11-27 |\n" if parent else ""
    original = index.read_text() + "\n项目自定义导航。\n" + extra
    index.write_text(original)
    for name in names:
        (tpl / name).write_text("# 说明\n\n固定来源与接手。\n")
        if name not in (tpl / "docs/INDEX.md").read_text():
            edit(tpl, "docs/INDEX.md", lambda t, n=name: t + f"\n| {n} | 专项说明 | 查用 | 有效 | 2026-11-27 |\n")
    plan = plan_upgrade(proj, template_dir=tpl)
    result = apply_upgrade(plan)
    assert result.checks_ok and not result.manual
    text = index.read_text()
    assert "项目自定义导航。" in text
    assert all(text.count(name) == (0 if parent else 1) for name in names)
    if parent:
        assert text == original
