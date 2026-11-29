"""Local Git and publication fixtures for release discovery tests."""

import hashlib
import io
import json
import zipfile

import pytest
from brownfield_fixture import commit, git, put

from devkit.core.release_origin import REGISTRY, Local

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


def replace_registry(repo, records, history=()):
    put(repo, REGISTRY, json.dumps({"schema": 1, "candidates": records, "published_observations": list(history)}))
    return commit(repo, "Record package evidence")
