"""Read-only version discovery, installed policies and acceptance."""

import hashlib
import json
import subprocess
from types import SimpleNamespace

import pytest
from brownfield_fixture import commit, git, put
from release_fixture import PACKAGE, Online, V, kit_wheel, published, replace_registry
from release_fixture import accepted as accepted

from devkit.cli import main
from devkit.core import release_policy, update_source
from devkit.core.release_origin import REGISTRY, Github


def test_offline_discovery_pins_git_and_leaves_project_and_configuration_unchanged(
    accepted, tmp_path, monkeypatch, capsys
):
    repo, datum, _ = accepted
    project = tmp_path / "test"
    config = tmp_path / "config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    manifest = {"template_version": V, "update_source": {"kind": "wheel", "pin": "1" * 64}, "pending": ["README.md"]}
    put(project, ".devkit/manifest.json", json.dumps(manifest))
    put(config, "devkit/update.json", json.dumps({"channel": "candidate"}))
    put(repo, REGISTRY, '{"uncommitted":"ignored"}')
    before = {
        file: file.read_bytes()
        for file in (
            repo / REGISTRY,
            project / ".devkit/manifest.json",
            config / "devkit/update.json",
            repo / ".git/index",
        )
    }
    monkeypatch.setattr(Github, "api", lambda *_a, **_kw: pytest.fail("offline invoked GitHub"))
    assert main(["update", "--discover", "--json", "--root", str(project), "--repository", str(repo)]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["preference"]["scope"] == report["shared_cli_recommendation"]["scope"] == "shared_cli"
    assert report["shared_cli_recommendation"]["channel"] == "candidate"
    assert report["project"]["value"]["launcher_binding"]["status"] == "unknown"
    assert report["project"]["value"]["tracking_policy"]["status"] == "unknown"
    assert report["recommendation"]["scope"] == "project" and report["recommendation"]["status"] == "unknown"
    assert report["project"]["value"]["pending_adoption"] == ["README.md"]
    assert report["upstream"]["remote_main"]["status"] == report["upstream"]["releases"]["status"] == "unknown"
    assert report["upstream"]["local_head"]["value"] == git(repo, "rev-parse", "HEAD")
    target = report["targets"]["candidate"]
    assert target["status"] == "verified" and target["sha256"] == datum["sha256"]
    assert target["template_comparison"] == "same_version_different_source"
    assert report["authorization"]["applied"] is False
    assert {file: file.read_bytes() for file in before} == before
    assert not (tmp_path / "state").exists()


def test_candidate_selects_exact_archived_wheel_and_rechecks_local_approval(accepted):
    repo, datum, wheel = accepted
    with pytest.raises(ValueError, match="持久本地 --wheel"):
        release_policy.candidate_source(None, repo, {})
    choice, target = release_policy.candidate_source(wheel, repo, {})
    assert target.pin == datum["sha256"] and target.commit == datum["commit"]
    target.verify_build()
    assert release_policy.candidate_source(None, None, choice) == (choice, target)
    wheel.write_bytes(wheel.read_bytes() + b"tamper")
    with pytest.raises(ValueError, match="SHA-256"):
        release_policy.candidate_source(wheel, repo, {})
    git(repo, "tag", f"v{V}", "HEAD")
    with pytest.raises(ValueError, match="标签.*冲突"):
        release_policy.candidate_source(wheel, repo, {})


def test_history_keeps_implicit_experiment_without_writing_a_new_choice(monkeypatch):
    old = {"channel": "experimental", "url": update_source.OFFICIAL}
    args = SimpleNamespace(
        channel=None,
        git_url=None,
        commit=None,
        wheel=None,
        sha256=None,
        experimental_ref=None,
    )
    seen = []

    def selected(channel, *fields, experimental_ref=None):
        seen.append((channel, experimental_ref))
        return update_source.Source("git", update_source.OFFICIAL, "a" * 40)

    monkeypatch.setattr(update_source, "select", selected)
    assert update_source.preference(args, old, None)[0] == old
    assert seen == [("experimental", update_source.EXPERIMENTAL)]
    args.experimental_ref, args.channel = "refs/heads/feat/new", "experimental"
    assert update_source.preference(args, old, None)[0]["ref"] == args.experimental_ref


def test_github_reads_all_pages_and_denied_404_is_unknown(monkeypatch):
    def run(argv, **kwargs):
        path = argv[-1]
        if path.endswith("/releases?per_page=100"):
            assert "--paginate" in argv and "--slurp" in argv
            return subprocess.CompletedProcess(argv, 0, b'[[{"tag_name":"v0.2.0"}],[{"tag_name":"v0.1.0"}]]', b"")
        return subprocess.CompletedProcess(argv, 1, b"", b"gh: Not Found (HTTP 404)")

    monkeypatch.setattr(subprocess, "run", run)
    state = release_policy.evidence()
    assert [item["tag"] for item in state["releases"]["items"]] == ["v0.2.0", "v0.1.0"]
    assert state["remote_main"]["status"] == state["remote_tags"]["status"] == "unknown"
    assert "404" in state["remote_main"]["reason"]
    assert release_policy.recommended("stable", state) is None


def test_discovery_refuses_mutating_option_combinations(capsys):
    assert main(["update", "--discover", "--channel", "candidate"]) == 1
    assert "仅接受" in capsys.readouterr().err
    with pytest.raises(SystemExit) as error:
        main(["update", "--discover", "--yes"])
    assert error.value.code == 2


def test_plain_discovery_lists_independent_targets_with_fixed_policy(accepted, tmp_path, monkeypatch, capsys):
    repo, datum, wheel = accepted
    config = tmp_path / "config"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(config))
    put(
        config,
        "devkit/update.json",
        json.dumps(
            {
                "channel": "fixed",
                "source": update_source.Source("wheel", str(wheel), datum["sha256"]).record(),
            }
        ),
    )
    assert main(["update", "--discover", "--repository", str(repo), "--root", str(tmp_path)]) == 0
    output = capsys.readouterr().out
    for part in (
        "正式稳定版",
        "已发布预发行",
        "签收候选",
        "本地 HEAD",
        "远端 main",
        "来源策略 fixed",
        "--repository",
        datum["artifact_commit"],
        datum["sha256"],
    ):
        assert part in output


def test_fixed_acceptance_can_precede_main_integration(accepted):
    repo, item, wheel = accepted
    git(repo, "checkout", "--orphan", "registry-main")
    git(repo, "rm", "-rf", ".")
    replace_registry(repo, [item])
    target = release_policy.recommended("candidate", release_policy.evidence(repo))
    assert target["status"] == "verified"
    assert release_policy.candidate_source(wheel, repo, {})[1].commit == item["commit"]
    item["integrated"] = item["artifact_commit"]
    replace_registry(repo, [item])
    assert release_policy.recommended("candidate", release_policy.evidence(repo))["status"] == "unknown"


def test_legacy_stable_is_disclosed_and_explicit_wheel_preserves_downloaded_bytes(accepted, monkeypatch, capsys):
    repo, item, wheel = accepted
    stable = "0.1.0"
    source_text = f"__version__ = '{stable}'\n"
    put(repo, PACKAGE, source_text)
    pin = commit(repo, "Stable")
    git(repo, "tag", f"v{stable}", pin)
    data = kit_wheel(stable, source_text)
    stable_wheel = wheel.with_name(f"devkit-{stable}-py3-none-any.whl")
    stable_wheel.write_bytes(data)
    row = published(stable, 1)
    row["id"] = 17
    monkeypatch.setattr(release_policy, "Github", lambda: Online(repo, [row], {1: data}))
    old = {"channel": "stable", "url": update_source.OFFICIAL}
    args = SimpleNamespace(channel=None, git_url=None, commit=None, wheel=None, sha256=None, experimental_ref=None)
    choice, target = update_source.preference(args, old, None)
    assert choice == old and target.kind == "git" and target.pin == pin
    assert "历史 stable Git" in capsys.readouterr().out
    args.channel = "stable"
    with pytest.raises(ValueError, match="持久本地 --wheel"):
        update_source.preference(args, old, None)
    args.wheel = stable_wheel
    choice, target = update_source.preference(args, old, None)
    assert target.kind == "wheel" and target.pin == hashlib.sha256(data).hexdigest() and target.commit == pin
    args.channel, args.wheel = None, None
    assert update_source.preference(args, choice, None) == (choice, target)
    row["id"] = 19
    with pytest.raises(ValueError, match="Release 身份"):
        update_source.preference(args, choice, None)


@pytest.mark.parametrize(
    "manifest,version,status",
    [
        ({"devkit_version": V}, V, "verified"),
        ({"devkit_version": V, "template_version": "invalid"}, None, "unknown"),
    ],
)
def test_discovery_uses_effective_template_contract(accepted, tmp_path, capsys, manifest, version, status):
    repo, _, _ = accepted
    project = tmp_path / "project"
    put(project, ".devkit/manifest.json", json.dumps(manifest))
    assert main(["update", "--discover", "--json", "--root", str(project), "--repository", str(repo)]) == 0
    report = json.loads(capsys.readouterr().out)
    data = report["project"]["value"]
    assert data["template_version"] == version and data["template_version_evidence"]["status"] == status
    assert report["upstream"]["publication_cache"]["status"] == "not_used"
