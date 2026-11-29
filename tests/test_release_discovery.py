"""Read-only discovery and independently checked release-channel evidence."""

import hashlib
import io
import json
import subprocess
import zipfile
from types import SimpleNamespace

import pytest
from brownfield_fixture import commit, git, put

from devkit.cli import main
from devkit.core import release_policy, update_source
from devkit.core.release_origin import REGISTRY, Github, Local

PACKAGE = "src/devkit/__init__.py"
V = "0.2.0a15"
WHEEL = f"devkit-{V}-py3-none-any.whl"


def extras(wheel):
    assets = {"devkit.pyz": b"zipapp", f"devkit-{V}.tar.gz": b"sdist"}
    sums = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in {WHEEL: wheel, **assets}.items())
    return {**assets, "SHA256SUMS": sums.encode()}


def zipped(entries):
    blob = io.BytesIO()
    with zipfile.ZipFile(blob, "w") as zip:
        for name, text in entries.items():
            zip.writestr(name, text)
    return blob.getvalue()


def kit_wheel(version, source, stamp=""):
    return zipped(
        {
            "devkit/__init__.py": source,
            f"devkit-{version}.dist-info/METADATA": f"Name: devkit\nVersion: {version}\n{stamp}",
        }
    )


@pytest.fixture
def accepted(tmp_path):
    repo = tmp_path / "kit"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "fixture@example.com")
    git(repo, "config", "user.name", "Fixture")
    source = f"__version__ = '{V}'\n"
    put(repo, PACKAGE, source)
    product = commit(repo, "Kit product")
    tree = git(repo, "rev-parse", f"{product}^{{tree}}")
    data = kit_wheel(V, source)
    archive = zipped({WHEEL: data, **extras(data)})
    sha = hashlib.sha256(data).hexdigest()
    put(repo, "docs/approval.md", f"Signed {product} {sha}\n")
    (repo / "docs/kit.zip").write_bytes(archive)
    artifact = commit(repo, "Signed wheel")
    datum = {
        "version": V,
        "status": "accepted",
        "commit": product,
        "tree": tree,
        "artifact_commit": artifact,
        "archive": "docs/kit.zip",
        "approval": "docs/approval.md",
        "wheel": WHEEL,
        "sha256": sha,
        "integrated": None,
        "observed": "2026-11-28",
        "supersedes": [],
        "limitations": [],
        "tag": f"v{V}",
    }
    put(repo, REGISTRY, json.dumps({"schema": 1, "candidates": [datum]}))
    commit(repo, "Registry")
    wheel = tmp_path / WHEEL
    wheel.write_bytes(data)
    return repo, datum, wheel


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


class Online(Local):
    def __init__(self, repo, releases, assets):
        super().__init__(repo)
        self.rows = releases
        self.assets = assets

    def releases(self):
        return self.rows

    def asset(self, asset):
        return self.assets[asset["id"]]


def published(version, asset_id, *, pre=False, draft=False):
    return {
        "tag_name": f"v{version}",
        "draft": draft,
        "prerelease": pre,
        "published_at": "2026-11-27T23:00:00Z",
        "assets": [{"name": f"devkit-{version}-py3-none-any.whl", "id": asset_id}],
    }


def attach_extras(row, assets):
    row.setdefault("id", 21)
    for asset_id, (name, data) in enumerate(extras(assets[row["assets"][0]["id"]]).items(), start=20):
        row["assets"].append({"name": name, "id": asset_id})
        assets[asset_id] = data


def test_independent_main_draft_tag_assets_and_immutable_registry(accepted, monkeypatch):
    repo, datum, wheel = accepted
    git(repo, "tag", "-am", "accepted", f"v{V}", datum["commit"])
    stable = "0.1.0"
    source = f"__version__ = '{stable}'\n"
    put(repo, PACKAGE, source)
    stable_pin = commit(repo, "Stable")
    stable_wheel = wheel.with_name(f"devkit-{stable}-py3-none-any.whl")
    stable_wheel.write_bytes(kit_wheel(stable, source))
    git(repo, "tag", f"v{stable}", stable_pin)
    put(repo, PACKAGE, "__version__ = '0.4.0'\n")
    main_pin = commit(repo, "Future main")
    git(repo, "tag", "v8.0.0", main_pin)
    rows = [
        published(stable, 1),
        published(V, 2, pre=True),
        published("1.0.0", 3, draft=True),
    ]
    assets = {1: stable_wheel.read_bytes(), 2: wheel.read_bytes()}
    attach_extras(rows[1], assets)
    monkeypatch.setattr(release_policy, "Github", lambda: Online(repo, rows, assets))
    state = release_policy.evidence()
    assert state["remote_main"]["value"] == main_pin
    assert state["remote_main"]["version"]["value"] == "0.4.0"
    assert state["releases"]["items"][-1]["status"] == "ineligible"
    assert state["remote_tags"]["value"]["v8.0.0"]["sha"] == main_pin
    assert release_policy.published_source("stable", stable_wheel)[1].commit == stable_pin
    assert release_policy.published_source("prerelease", wheel)[1].commit == datum["commit"]

    assets[2] = kit_wheel(V, f"__version__ = '{V}'\n", "Summary: substituted same source files\n")
    state = release_policy.evidence()
    assert release_policy.recommended("candidate", state)["status"] == "unknown"
    with pytest.raises(ValueError, match="登记冲突|登记.*冲突"):
        release_policy.published_source("prerelease")
    assert release_policy.published_source("stable", stable_wheel)[1].commit == stable_pin

    rows[1]["assets"] = []
    with pytest.raises(ValueError, match="wheel"):
        release_policy.published_source("prerelease")
    rows[1]["tag_name"] = "v0.2.0a99"
    with pytest.raises(ValueError, match="缺少 Git 标签"):
        release_policy.published_source("prerelease")


def test_prompts_do_not_fall_back_to_older_targets_after_failed_new_release(accepted, monkeypatch):
    repo, datum, wheel = accepted
    git(repo, "tag", f"v{V}", datum["commit"])
    rows = [published(V, 1, pre=True), published("0.3.0rc1", 2, pre=True)]
    monkeypatch.setattr(release_policy, "Github", lambda: Online(repo, rows, {1: wheel.read_bytes()}))
    state = release_policy.evidence()
    assert release_policy.recommended("candidate", state)["status"] == "verified"
    target = release_policy.recommended("prerelease", state)
    assert target["version"] == "0.3.0rc1" and target["status"] == "unknown"
    with pytest.raises(ValueError, match="缺少 Git 标签"):
        release_policy.published_source("prerelease")


def test_discovery_refuses_mutating_option_combinations(capsys):
    assert main(["update", "--discover", "--channel", "candidate"]) == 1
    assert "仅接受" in capsys.readouterr().err
    with pytest.raises(SystemExit) as error:
        main(["update", "--discover", "--yes"])
    assert error.value.code == 2


def test_historical_observations_stay_stale_and_detect_changed_assets(accepted, monkeypatch):
    repo, datum, wheel = accepted
    row = published(V, 1, pre=True)
    row["id"] = 70
    git(repo, "tag", f"v{V}", datum["commit"])
    directory = json.loads((repo / REGISTRY).read_text())
    directory["published_observations"] = [
        {
            "tag": f"v{V}",
            "version": V,
            "prerelease": True,
            "commit": datum["commit"],
            "release_id": 70,
            "observed": "2026-11-27",
            "assets": {"SHA256SUMS": hashlib.sha256(extras(wheel.read_bytes())["SHA256SUMS"]).hexdigest()},
        }
    ]
    put(repo, REGISTRY, json.dumps(directory))
    commit(repo, "History")
    offline = release_policy.evidence(repo)
    assert offline["published_observations"]["value"][0]["status"] == "stale"
    assert release_policy.recommended("prerelease", offline)["status"] == "stale"
    assets = {1: wheel.read_bytes()}
    attach_extras(row, assets)
    checksums = next(asset["id"] for asset in row["assets"] if asset["name"] == "SHA256SUMS")
    assets[checksums] = b"changed"
    monkeypatch.setattr(release_policy, "Github", lambda: Online(repo, [row], assets))
    with pytest.raises(ValueError, match="资产摘要已变化"):
        release_policy.published_source("prerelease")
    assets[checksums] = extras(wheel.read_bytes())["SHA256SUMS"]
    assert release_policy.published_source("prerelease", wheel)[1].commit == datum["commit"]
    directory["candidates"] = []
    put(repo, REGISTRY, json.dumps(directory))
    commit(repo, "Legacy release with only a historical manifest")
    assert release_policy.published_source("prerelease", wheel)[1].commit == datum["commit"]
    with io.BytesIO(assets[1]) as changed:
        with zipfile.ZipFile(changed, "a") as archive:
            archive.comment = b"same source, changed distribution"
        assets[1] = changed.getvalue()
    with pytest.raises(ValueError, match="SHA256SUMS"):
        release_policy.published_source("prerelease", wheel)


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


def replace_registry(repo, records, history=()):
    put(repo, REGISTRY, json.dumps({"schema": 1, "candidates": records, "published_observations": list(history)}))
    return commit(repo, "Record package evidence")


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


def test_missing_release_extras_preserve_independent_candidate(accepted, monkeypatch):
    repo, item, wheel = accepted
    git(repo, "tag", f"v{V}", item["commit"])
    row = published(V, 1, pre=True)
    assets = {1: wheel.read_bytes()}
    monkeypatch.setattr(release_policy, "Github", lambda: Online(repo, [row], assets))
    state = release_policy.evidence()
    assert release_policy.recommended("candidate", state)["status"] == "verified"
    assert release_policy.recommended("prerelease", state)["status"] == "unknown"
    with pytest.raises(ValueError, match="资产缺失"):
        release_policy.published_source("prerelease", wheel)
    attach_extras(row, assets)
    state = release_policy.evidence()
    assert release_policy.recommended("prerelease", state)["verified_scope"] == "signed_release"
    row["assets"].append({"id": 99, "name": "unapproved.txt", "state": "uploaded", "size": 1})
    assert release_policy.recommended("prerelease", release_policy.evidence())["status"] == "unknown"
    row["assets"].pop()
    assets[20] = b"substituted pyz"
    state = release_policy.evidence()
    assert release_policy.recommended("prerelease", state)["status"] == "unknown"
    assert release_policy.recommended("candidate", state)["status"] == "unknown"


def test_conflicting_accepted_records_disable_matching_release_and_candidate(accepted, monkeypatch):
    repo, item, wheel = accepted
    source = f"__version__ = '{V}'\n"
    alternative = kit_wheel(V, source, "Summary: different wheel\n")
    alternate_sha = hashlib.sha256(alternative).hexdigest()
    put(repo, "docs/approval.md", f"Signed {item['commit']} {alternate_sha}")
    (repo / "docs/kit.zip").write_bytes(zipped({WHEEL: alternative, **extras(alternative)}))
    artifact = commit(repo, "Different signed wheel")
    other = {**item, "sha256": alternate_sha, "artifact_commit": artifact}
    replace_registry(repo, [item, other])
    git(repo, "tag", f"v{V}", item["commit"])
    row = published(V, 1, pre=True)
    assets = {1: wheel.read_bytes()}
    attach_extras(row, assets)
    monkeypatch.setattr(release_policy, "Github", lambda: Online(repo, [row], assets))
    for channel in ("candidate", "prerelease"):
        assert release_policy.recommended(channel, release_policy.evidence())["status"] == "unknown"
    with pytest.raises(ValueError, match="登记冲突|登记.*冲突"):
        release_policy.published_source("prerelease", wheel)


@pytest.mark.parametrize("inaccessible", [REGISTRY, "docs/approval.md"])
def test_unreadable_registry_or_approval_blocks_publication(accepted, monkeypatch, inaccessible):
    from devkit.core.release_origin import EvidenceUnavailable

    repo, item, wheel = accepted
    git(repo, "tag", f"v{V}", item["commit"])
    row = published(V, 1, pre=True)
    assets = {1: wheel.read_bytes()}
    attach_extras(row, assets)

    class Denied(Online):
        def blob(self, pin, path):
            if path == inaccessible:
                raise EvidenceUnavailable("HTTP 404")
            return super().blob(pin, path)

    monkeypatch.setattr(release_policy, "Github", lambda: Denied(repo, [row], assets))
    with pytest.raises(ValueError, match="登记不可核对.*404"):
        release_policy.published_source("prerelease", wheel)


def test_historical_draft_or_withdrawn_target_cannot_fall_back(accepted, monkeypatch):
    repo, item, _ = accepted
    old = "0.1.0a2"
    source = f"__version__ = '{old}'\n"
    put(repo, PACKAGE, source)
    git(repo, "tag", f"v{old}", commit(repo, "Older prerelease"))
    row = {"version": V, "tag": f"v{V}", "commit": item["commit"], "observed": "2026-11-28", "prerelease": True}
    replace_registry(repo, [item], [row])
    rows = [published(old, 1, pre=True), published(V, 2, pre=True, draft=True)]
    monkeypatch.setattr(release_policy, "Github", lambda: Online(repo, rows, {1: kit_wheel(old, source)}))
    target = release_policy.recommended("prerelease", release_policy.evidence())
    assert target["version"] == V and target["status"] == "stale"
    with pytest.raises(ValueError, match="历史发布观察"):
        release_policy.published_source("prerelease")
    row["status"] = "withdrawn"
    replace_registry(repo, [{**item, "status": "withdrawn"}], [row])
    assert release_policy.recommended("candidate", release_policy.evidence())["status"] == "unknown"
    with pytest.raises(ValueError, match="撤回"):
        release_policy.published_source("prerelease")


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


def test_offline_candidate_conflicts_with_recorded_pyz(accepted):
    repo, item, _ = accepted
    history = dict(
        tag=item["tag"],
        version=V,
        commit=item["commit"],
        prerelease=True,
        observed="2026-11-28",
        assets={item["wheel"]: item["sha256"], "devkit.pyz": "f" * 64},
    )
    replace_registry(repo, [item], [history])
    observed = release_policy.recommended("candidate", release_policy.evidence(repo))
    assert observed["status"] == "unknown" and "历史摘要" in observed["reason"]
