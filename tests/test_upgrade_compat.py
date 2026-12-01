"""Actual writer direction, local update confirmation and scope-bound receipts."""

import json

import pytest
from upgrade_fixtures import base_proj, edit, manifest, proj, tpl, tree_hash, up  # noqa: F401

from devkit.cli import main
from devkit.commands import upgrade as cmd


@pytest.mark.parametrize(
    "extra",
    [
        ["upgrade", "--dry-run"],
        ["upgrade"],
        ["upgrade", "--apply"],
        ["vendor"],
        ["skill", "disable", "devkit-accept"],
        ["gen"],
        ["gen", "--install-user", "--yes"],
    ],
)
def test_newer_template_rejects_all_proven_writers(proj, tmp_path, monkeypatch, capsys, extra):
    from devkit.core.brownfield import git

    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    data = manifest(proj)
    data["template_version"] = "9.0.0"
    # A stale devkit_version must not win over the template's actual version.
    (proj / ".devkit/manifest.json").write_text(json.dumps(data))
    before = tree_hash(proj)
    refs = git(proj, "for-each-ref") if (proj / ".git").exists() else None
    assert main([*extra, "--root", str(proj)]) == 1
    assert "拒绝隐式降级" in capsys.readouterr().err
    assert tree_hash(proj) == before and not (tmp_path / "state").exists()
    if refs is not None:
        assert git(proj, "for-each-ref") == refs


def test_supported_version_direction_and_unknown_manifest():
    from devkit.core.upgrade_plan import check_direction
    from devkit.migrations import version_key

    releases = ["0.2.dev1", "0.2a2", "0.2a9", "0.2a10", "0.2b1", "0.2rc1", "0.2", "0.2+design.2", "0.2+design.10"]
    assert list(map(version_key, releases)) == sorted(map(version_key, releases))
    assert version_key("0.2") == version_key("0.2.0")
    assert check_direction({"devkit_version": "0.2a2"}, "0.2a9") == "0.2a2"
    for data in ({}, {"template_version": ""}, {"template_version": "0.2a2invalid"}, {"template_version": None}):
        with pytest.raises(ValueError):
            check_direction(data, "0.2a9")


def test_apply_rechecks_confirmation_and_preserves_files(proj, monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    marker = proj / ".devkit/manifest.json"
    target = manifest(proj)
    target["template_version"] = "0.2.0a9"
    marker.write_text(json.dumps(target))
    target["template_version"] = "9.0"

    def replace_during_confirmation(_):
        marker.write_text(json.dumps(target))
        return "y"

    monkeypatch.setattr("builtins.input", replace_during_confirmation)
    assert main(["upgrade", "--root", str(proj), "--apply"]) == 1
    assert json.loads(marker.read_text()) == target
    assert not (tmp_path / "state").exists()


def test_local_receipt_is_bound_to_branch_and_restores_original_source(proj, tmp_path, monkeypatch):
    from devkit import __version__
    from devkit.core.brownfield import git
    from devkit.core.update_journal import state_dir

    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    git(proj, "init", "-b", "discussion/intake")
    git(proj, "symbolic-ref", "HEAD", "refs/heads/discussion/intake")
    data = manifest(proj)
    data["template_version"] = data["devkit_version"] = "0.1.0"
    data["update_source"] = {"kind": "git", "url": "file:///old-kit", "pin": "1" * 40}
    (proj / ".devkit/manifest.json").write_text(json.dumps(data))
    git(proj, "add", ".")
    git(
        proj,
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=test@invalid",
        "commit",
        "-qm",
        "project",
    )
    other = tmp_path / "sibling"
    git(proj, "worktree", "add", "-b", "investigation", str(other))
    (other / "in-flight").write_text("mine")
    sibling = tree_hash(other)
    refs = git(proj, "for-each-ref")
    source = {"kind": "wheel", "url": "/fixed.whl", "pin": "f" * 64}
    monkeypatch.setattr(cmd, "current_source", lambda: source)
    assert main(["upgrade", "--root", str(proj)]) == 0
    assert (manifest(proj)["template_version"], manifest(proj)["update_source"]) == (__version__, source)
    assert git(proj, "for-each-ref") == refs and tree_hash(other) == sibling
    (receipt,) = state_dir().glob("run-*/update.json")
    restore = ["update", "--root", str(proj), "--restore-template", str(receipt), "--yes"]
    git(proj, "switch", "-qc", "other")
    assert main(restore) == 1
    assert manifest(proj)["template_version"] == __version__
    git(proj, "switch", "-q", "discussion/intake")
    assert main(restore) == 0 and manifest(proj) == data
    assert tree_hash(other) == sibling


def test_local_source_only_preview_and_confirmed_noop(proj, tmp_path, monkeypatch, capsys):
    from devkit.core.update_journal import state_dir

    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    source = {"kind": "wheel", "url": "/verified.whl", "pin": "c" * 64}
    monkeypatch.setattr(cmd, "current_source", lambda: source)
    before = tree_hash(proj)
    args = ["upgrade", "--root", str(proj)]
    assert main([*args, "--dry-run"]) == 0
    report = capsys.readouterr().out
    assert "计划写入项目清单" in report and "verified.whl" in report
    assert tree_hash(proj) == before and not state_dir().exists()
    monkeypatch.setattr("builtins.input", lambda _: "y")
    assert main([*args, "--apply"]) == 0
    receipts = list(state_dir().glob("*/update.json"))
    assert len(receipts) == 1 and manifest(proj)["update_source"] == source
    monkeypatch.setattr("builtins.input", lambda _: pytest.fail("无变化时不应请求确认"))
    assert main([*args, "--apply"]) == 0
    assert list(state_dir().glob("*/update.json")) == receipts


def test_navigation_review_preserves_local_rules_and_deleted_guide(proj, capsys):
    from devkit.core.upgrade import plan_upgrade
    from devkit.core.upgrade_worker import describe

    guide = proj / "docs/agents/guide.md"
    original = guide.read_bytes()
    guide.unlink()
    manual = proj / "docs/manual/continuity.md"
    local = manual.read_text().replace("## 用日常语言开始", "## 本项目协作")
    manual.write_text(local)
    before = tree_hash(proj)
    report = describe(plan_upgrade(proj))
    assert set(report["navigation"]) == {
        "docs/agents/guide.md（版本发现：是不是最新）",
        "docs/manual/continuity.md（用日常语言开始）",
    }
    assert not report["manual"] and not report["writes"]
    assert main(["upgrade", "--root", str(proj), "--dry-run"]) == 0
    preview = capsys.readouterr().out
    assert all(n in preview for n in report["navigation"]) and "init <仓外空目录>" in preview
    assert tree_hash(proj) == before
    guide.write_bytes(original)
    assert describe(plan_upgrade(proj))["navigation"] == ["docs/manual/continuity.md（用日常语言开始）"]


def test_only_missing_version_navigation_is_offered_per_file(proj):
    from devkit.core.upgrade import plan_upgrade
    from devkit.core.upgrade_worker import describe

    files = ("AGENTS.md", "docs/agents/guide.md")
    originals = {name: (proj / name).read_text() for name in files}
    for name, original in originals.items():
        (proj / name).write_text("\n".join(line for line in original.split("\n") if "是不是最新" not in line))
    for index, name in enumerate(files):
        before = tree_hash(proj)
        report = describe(plan_upgrade(proj))
        assert {row.split("（")[0] for row in report["navigation"]} == set(files[index:])
        assert all("版本发现" in row for row in report["navigation"])
        assert not report["writes"] and before == tree_hash(proj)
        (proj / name).write_text(originals[name] + "\n本项目另有约定。\n")
    assert describe(plan_upgrade(proj))["navigation"] == []


def test_upgrade_offers_only_shared_web_instructions_and_preserves_stage_edits(proj):
    from devkit.core.upgrade import plan_upgrade
    from devkit.core.upgrade_worker import describe

    rel = "docs/manual/stage-projects.md"
    manual = proj / rel
    shared = "### 五个项目共用的项目说明"
    stage = "### S0 资料接收"
    before, body = manual.read_text().split(shared)
    current, stages = body.split(stage, 1)
    local = before + shared + "\n\n旧共用说明\n\n" + stage + "（项目另有约定）" + stages
    manual.write_text(local)
    report = describe(plan_upgrade(proj))
    assert report["navigation"] == [f"{rel}（五个项目共用的项目说明）"]
    assert not report["writes"] and manual.read_text() == local
    manual.write_text(local.replace("\n\n旧共用说明\n\n", current))
    assert describe(plan_upgrade(proj))["navigation"] == []


@pytest.mark.parametrize("modified", [False, True], ids=["generated", "edited"])
def test_refresh_current_project_skill_index_only_when_reproducible(proj, tpl, modified):
    rel = "docs/agents/skills.md"
    index = proj / rel
    assert main(["skill", "new", "mine", "--root", str(proj)]) == 0
    assert main(["skill", "disable", "devkit-accept", "--root", str(proj)]) == 0
    if modified:
        index.write_bytes(index.read_bytes() + b"\nlocal annotation\n")
    original = index.read_bytes()
    edit(tpl, "toolkit/skills/kickoff/SKILL.md", lambda s: s.replace("description: ", "description: 新版启动方法。", 1))
    plan, result = up(proj, tpl)
    action = next(a for a in plan.actions if a.rel == rel)
    if modified:
        assert result.manual and action.kind == "new"
        assert index.read_bytes() == original
        assert (proj / (rel + ".new")).read_bytes() == action.data
    else:
        assert not result.manual and action.kind == "overwrite"
        assert index.read_bytes() != original and index.read_bytes() == action.data
        text = index.read_text()
        assert "新版启动方法。" in text and "| mine |" in text and "| devkit-accept |" not in text
        assert not (proj / (rel + ".new")).exists()


def test_generated_index_handles_absent_inactive_source_and_refuses_link(proj):
    from devkit.core.skills import matches_generated_index

    upstream = "grilling"
    assert main(["skill", "disable", upstream, "--root", str(proj)]) == 0
    current = (proj / "docs/agents/skills.md").read_bytes()
    (proj / "toolkit/upstream/mattpocock" / upstream / "SKILL.md").unlink()
    assert matches_generated_index(proj, current)
    source = proj / "toolkit/skills/kickoff/SKILL.md"
    relocated = proj.parent / "same.md"
    source.rename(relocated)
    source.symlink_to(relocated)
    assert not matches_generated_index(proj, current)
