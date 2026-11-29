"""Exercise Kit release identity and independent readback using an isolated Git repository."""

import hashlib
import importlib.util
import json
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/verify-release.py"
spec = importlib.util.spec_from_file_location("kit_publication", SCRIPT)
publication = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publication)


@pytest.fixture
def approved(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()

    def commit(message):
        git("add", ".")
        git("commit", "-qm", message)
        return git("rev-parse", "HEAD")

    git("init", "-qb", "main")
    git("config", "user.name", "Release fixture")
    git("config", "user.email", "test@fixture.invalid")
    p = Path("src/devkit")
    p.mkdir(parents=True)
    (p / "__init__.py").write_text('__version__ = "1.0.0rc1"\n')
    product = commit("product")
    git("switch", "-qc", "review")
    docs = Path("docs/handoff")
    docs.mkdir(parents=True)
    wheel = "devkit-1.0.0rc1-py3-none-any.whl"
    artifacts = {wheel: b"approved wheel", "devkit.pyz": b"approved pyz", "devkit-1.0.0rc1.tar.gz": b"approved sdist"}
    sums = {name: hashlib.sha256(data).hexdigest() for name, data in artifacts.items()}
    artifacts["SHA256SUMS"] = "".join(f"{v}  {k}\n" for k, v in sums.items()).encode()
    archive = docs / "release.zip"
    with zipfile.ZipFile(archive, "w") as z:
        for name, data in artifacts.items():
            z.writestr(name, data)
    approval = docs / "acceptance.md"
    approval.write_text("fixture reviewer accepted fixed artifact")
    receipt = commit("acceptance")
    git("switch", "-q", "main")
    git("merge", "--no-ff", "-qm", "integrate", "review")
    row = dict(
        version="1.0.0rc1",
        tag="v1.0.0rc1",
        status="accepted",
        publication="published",
        wheel=wheel,
        sha256=sums[wheel],
        commit=product,
        tree=git("rev-parse", product + "^{tree}"),
        archive=str(archive),
        archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        artifact_commit=receipt,
        approval=str(approval),
        approval_commit=receipt,
        integrated=git("rev-parse", "HEAD"),
    )
    Path(publication.REGISTRY).write_text(json.dumps({"schema": 1, "candidates": [row]}))
    base = commit("record")
    return row, artifacts, base, commit


def test_registered_plan_and_immutable_identity(approved):
    row, files, base, commit = approved
    assert publication.version_record(row["version"], row["commit"], base) == row
    assert publication.approved_files(row) == files
    with pytest.raises(ValueError, match="摘要"):
        publication.approved_files({**row, "sha256": "0" * 64})
    with pytest.raises(ValueError, match="产品提交"):
        publication.version_record(row["version"], base, base)
    p = Path(publication.REGISTRY)
    data = json.loads(p.read_bytes())
    data["candidates"][0]["publication"] = "blocked"
    p.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="已发布"):
        publication.check_history(base, commit("erase publication"))


def test_independent_release_readback(approved, tmp_path, monkeypatch):
    row, files, _, _ = approved
    notes = tmp_path / "notes.md"
    notes.write_text("approved release notes\n")
    mock = tmp_path / "endpoint"
    mock.mkdir()
    remote = {
        "draft": False,
        "prerelease": True,
        "published_at": "2026-11-28",
        "tag_name": row["tag"],
        "body": notes.read_text(),
        "assets": [{"name": name} for name in files],
        "html_url": "fixture-release",
    }
    for name, raw in files.items():
        (mock / name).write_bytes(raw)

    def api(argv, **kwargs):
        assert argv[:2] == ["gh", "api"]
        if "/commits/" in argv[2]:
            return row["commit"]
        assert "/releases/tags/" in argv[2]
        return json.dumps(remote).encode()

    def download(argv, *, check):
        assert argv[:3] == ["gh", "release", "download"] and check
        for path in mock.iterdir():
            shutil.copy(path, Path(argv[-1]) / path.name)

    monkeypatch.setattr(subprocess, "check_output", api)
    monkeypatch.setattr(subprocess, "run", download)
    assert publication.readback(row, files, notes) == "fixture-release"
    remote["draft"] = True
    with pytest.raises(ValueError, match="可见状态"):
        publication.readback(row, files, notes)
    remote["draft"] = False
    (mock / row["wheel"]).write_bytes(b"replaced")
    with pytest.raises(ValueError, match="回下载"):
        publication.readback(row, files, notes)
