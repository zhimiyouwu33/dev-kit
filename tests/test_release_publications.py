"""Publication identity, availability and conflicts."""

import hashlib
import io
import json
import zipfile

import pytest
from brownfield_fixture import commit, git, put
from release_fixture import (
    PACKAGE,
    WHEEL,
    Online,
    V,
    attach_extras,
    extras,
    kit_wheel,
    published,
    replace_registry,
    zipped,
)
from release_fixture import accepted as accepted

from devkit.core import release_policy
from devkit.core.release_origin import REGISTRY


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
