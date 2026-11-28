"""Fixed targets, protected user edits and real regional refs at two verified commits."""

import json
from pathlib import Path

import pytest
from brownfield_fixture import commit, git, put
from design_pilot import CORE, PORT
from test_r2_iteration import sample

from devkit.core import update_regions as regions
from devkit.core import update_source as uv
from devkit.core.brownfield_candidate import advance_verified
from devkit.core.codex_user import install_user
from devkit.runtime import design_gate
from devkit.runtime.region_lock import region_lock


def test_official_targets_pin_once_and_reject_substitution(monkeypatch):
    a, b = "a" * 40, "b" * 40
    lines = f"{a} refs/tags/v1.2.3\n{b} refs/tags/v1.2.3^{{}}\n{a} refs/tags/v10.0.0a1"
    published = {"tagName": "v1.2.3", "isDraft": False, "isPrerelease": False, "publishedAt": "2026-11-27"}
    # A newer semver tag without a GitHub Release is not the stable install.
    lines += f"\n{a} refs/tags/v20.0.0"

    def release_view(*args):
        if args[0] == "gh":
            assert args[args.index("--repo") + 1] == "github.com/zhimiyouwu33/workflow-kit"
            return json.dumps(published)
        return lines

    monkeypatch.setattr(uv, "run", release_view)
    stable = uv.select("stable")
    assert stable.pin == b
    monkeypatch.setattr(uv, "run", lambda *_: f"{a} {uv.EXPERIMENTAL}")
    old = uv.select("experimental")
    monkeypatch.setattr(uv, "run", lambda *_: f"{b} {uv.EXPERIMENTAL}")
    assert old.spec().endswith(a) and uv.select("experimental").pin == b
    with pytest.raises(ValueError):
        uv.select("stable", "file:///tmp/alt", a)
    with pytest.raises(ValueError):
        uv.select("fixed", "file:///tmp/alt", "main")


def test_host_preserves_marked_customizations_and_other_owner(tmp_path):
    from test_codex_user import make_project

    a, home = make_project(tmp_path), tmp_path / "home"
    role = "toolkit/generated/codex-agents/devkit-tester.toml"
    dst = home / ".codex/agents/devkit-tester.toml"
    install_user(a, home, True)
    src = a / role
    src.write_text(src.read_text() + "\n# candidate\n")
    assert any("保留" in s for s in install_user(a, home, True, owner_root=tmp_path / "another"))
    assert dst.read_bytes() != src.read_bytes()
    assert any("更新" in s for s in install_user(a, home, True))
    assert dst.read_bytes() == src.read_bytes()
    dst.write_text(dst.read_text().replace('model = "', 'model = "custom-'))
    hooks = home / ".codex/hooks.json"
    custom = json.loads(hooks.read_text())
    custom["hooks"]["SessionStart"][0]["hooks"][0]["timeout"] = 88
    hooks.write_text(json.dumps(custom))
    before = dst.read_bytes(), hooks.read_bytes()
    assert len([s for s in install_user(a, home, True) if "保留" in s]) == 2
    assert before == (dst.read_bytes(), hooks.read_bytes())


def test_regions_defer_live_work_and_compare_and_swap(tmp_path):
    p = sample(tmp_path)
    root = p.root
    old = git(root, "rev-parse", "HEAD")
    areas = regions.inventory(root, old)
    assert all(a.reasons == ["未派发"] for a in areas)
    p.run("spawn", CORE, "--root", root)
    wt = p.worktree(CORE)
    assert regions.project(wt / "modules") == root
    port = "integ/shells-clients"
    git(root, "branch", port, old)
    manifest = root / ".devkit/manifest.json"
    meta = json.loads(manifest.read_text())
    meta["update_source"] = {"kind": "git", "url": "file:///fixture", "pin": "a" * 40}
    manifest.write_text(json.dumps(meta))
    new = commit(root, "chore: advance test baseline")
    with pytest.raises(ValueError):
        regions.require_verified(root, new)
    p.run("design", "verify", "--root", root)
    busy, idle = regions.inventory(root, new)
    assert regions.require_public_writer(root, new, [busy, idle])["branch"] == "refs/heads/main"
    assert busy.node == CORE and "获派在途" in busy.reasons
    assert idle.node == PORT and idle.eligible
    with pytest.raises(ValueError, match="基础设施"):
        advance_verified(root, new, idle, [idle])
    regions.record_infrastructure(root, old, new, [".devkit/manifest.json"], meta["update_source"])
    with region_lock(root):
        with pytest.raises(ValueError, match="正在执行"):
            with region_lock(wt):
                pass
        advance_verified(root, new, idle, [idle])
    assert git(root, "rev-parse", port) == new and git(wt, "rev-parse", "HEAD") == old
    assert design_gate.require_ready(root, new)
    git(root, "worktree", "add", str(tmp_path / "parked"), port)
    with pytest.raises(ValueError, match="变化"):
        advance_verified(root, new, idle, [idle])
    memo = wt / f"modules/{CORE}/memory/STATE.md"
    memo.write_text(memo.read_text() + "\n未合并的区域成果。\n")
    own = commit(wt, "feat: keep independent work")
    put(wt, "mine.txt", "dirty")
    reasons = regions.inventory(root, new)[0].reasons
    assert {"未提交", "未合并", "获派在途"} <= set(reasons)
    assert Path(wt, "mine.txt").read_text() == "dirty"
    assert git(wt, "rev-parse", "HEAD") == own
    git(root, "worktree", "remove", str(tmp_path / "parked"))
    put(root, "rates/unreviewed.py", "def discount(): return 8\n")
    commit(root, "feat: direct business commit without a joint candidate")
    p.run("design", "verify", "--root", root, expected=1)
    p.synthetic_review()
    p.approve("Fixture approves design only; no regional joint delivery.")
    unreviewed = git(root, "rev-parse", "HEAD")
    idle = next(a for a in regions.inventory(root, unreviewed) if a.node == PORT)
    with pytest.raises(ValueError, match="基础设施"):
        advance_verified(root, unreviewed, idle, [idle])
    assert git(root, "rev-parse", port) == new


def test_unknown_public_branch_rejected_before_template_stage(tmp_path):
    root = tmp_path / "work"
    root.mkdir()
    git(root, "init", "-b", "discussion/intake")
    put(root, ".devkit/manifest.json", "{}")
    initial = commit(root, "template")
    git(root, "branch", "integ/kernel")
    areas = regions.inventory(root, initial)
    refs = git(root, "for-each-ref")
    with pytest.raises(ValueError, match="upgrade --root"):
        regions.require_public_writer(root, initial, areas)
    assert git(root, "for-each-ref") == refs
    assert git(root, "status", "--porcelain") == ""


@pytest.mark.parametrize("mode", [[], ["--dry-run"], ["--yes"], ["--apply"], ["--resume"]])
def test_unified_direction_precedes_confirmation_and_failure_receipt(tmp_path, monkeypatch, capsys, mode):
    from devkit.cli import main
    from devkit.core import update_install, update_preview
    from devkit.core.update_journal import Receipt, configuration, state_dir

    root = tmp_path / "project"
    root.mkdir()
    meta = {"template_version": "0.2.0a9", "devkit_version": "0.2.0a1"}
    put(root, ".devkit/manifest.json", json.dumps(meta))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    old = uv.Source("git", "file:///controller", "1" * 40)
    target = uv.Source("git", "file:///target", "2" * 40)
    current = update_install.Installed("/ignored/bin/devkit", "0.2.0a10", "/ignored/bin/python", old, "c" * 64)
    monkeypatch.setattr(update_install, "installed", lambda: current)
    monkeypatch.setattr(
        update_preview, "package", lambda target, path: update_preview.Package(path, "0.2.0a2", "a" * 64)
    )
    arguments = ["--channel", "fixed", "--git-url", target.url, "--commit", target.pin, *mode]
    before = {}
    if mode == ["--resume"]:
        receipt = Receipt.create(
            root=str(root),
            choice={"channel": "fixed", "source": target.record()},
            target=target.record(),
            checkout=regions.checkout_identity(root),
        )
        before[receipt.path] = receipt.path.read_bytes()
        arguments = ["--resume", str(receipt.path), "--yes"]
    assert main(["update", "--root", str(root), *arguments]) == 1
    assert "拒绝隐式降级" in capsys.readouterr().err
    assert not configuration().exists() and json.loads((root / ".devkit/manifest.json").read_text()) == meta
    assert {p: p.read_bytes() for p in state_dir().rglob("update.json")} == before
