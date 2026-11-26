import hashlib
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "src" / "devkit" / "templates"
BUILD = ROOT / "scripts" / "build-release.py"

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="需要 uv")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    subprocess.run([sys.executable, str(BUILD), "--out-dir", str(out)], check=True, capture_output=True)
    return out


def _expected():
    return sorted(p.relative_to(ROOT / "src").as_posix() for p in TEMPLATES.rglob("*") if p.is_file())


def test_wheel_and_sdist_contain_templates(built):
    expected = _expected()
    assert expected
    wheel = next(built.glob("*.whl"))
    with zipfile.ZipFile(wheel) as z:
        names = set(z.namelist())
    assert [e for e in expected if e not in names] == []
    sdist = next(built.glob("*.tar.gz"))
    with tarfile.open(sdist) as t:
        snames = {n.split("/", 1)[1] for n in t.getnames() if "/" in n}
    assert [f"src/{e}" for e in expected if f"src/{e}" not in snames] == []
    assert {n.split("/", 1)[0] for n in snames} <= {".gitignore", "src", "README.md", "pyproject.toml", "PKG-INFO"}
    with zipfile.ZipFile(built / "devkit.pyz") as app:
        package = {n for n in names if n.startswith("devkit/") and not n.endswith("/")}
        assert {n for n in app.namelist() if not n.endswith("/")} == package | {"__main__.py"}


def test_release_checksums(built):
    wheel = next(built.glob("*.whl"))
    sdist = next(built.glob("*.tar.gz"))
    assets = sorted([wheel, sdist, built / "devkit.pyz"])
    sums = built / "SHA256SUMS"
    assert set(built.iterdir()) == {*assets, sums}
    expected = [f"{hashlib.sha256(a.read_bytes()).hexdigest()}  {a.name}" for a in assets]
    assert sums.read_text(encoding="utf-8").splitlines() == expected


def test_build_preserves_nonempty_output(tmp_path):
    keep = tmp_path / "existing"
    keep.write_text("保留", encoding="utf-8")
    result = subprocess.run([sys.executable, str(BUILD), "--out-dir", str(tmp_path)], capture_output=True)
    assert result.returncode != 0
    assert list(tmp_path.iterdir()) == [keep]
    assert keep.read_text(encoding="utf-8") == "保留"


def test_failed_build_leaves_no_partial_output(tmp_path):
    out = tmp_path / "dist"
    result = subprocess.run(
        [sys.executable, str(BUILD), "--out-dir", str(out)],
        env={**os.environ, "PATH": str(tmp_path)},
        capture_output=True,
    )
    assert result.returncode != 0
    assert list(tmp_path.iterdir()) == []


def test_zipapp_initializes_and_lints(built, tmp_path):
    cmd = [sys.executable, "-I", str(built / "devkit.pyz")]
    version = subprocess.check_output([*cmd, "--version"], cwd=tmp_path, text=True)
    assert version.startswith("devkit ")
    target = tmp_path / "demo"
    init = [*cmd, "init", str(target), "--name", "示例", "--lang", "python"]
    subprocess.run(init, cwd=tmp_path, check=True)
    assert (target / "pyproject.toml").is_file()
    assert (target / ".claude/settings.json").is_file()
    subprocess.run([*cmd, "lint", "--strict"], cwd=target, check=True)
    assert subprocess.run(init, cwd=tmp_path, capture_output=True).returncode == 1


def test_wheel_installs_and_runs(built, tmp_path):
    wheel = next(built.glob("*.whl"))
    venv = tmp_path / "venv"
    subprocess.run(["uv", "venv", "--python", sys.executable, str(venv)], check=True, capture_output=True)
    py = venv / "bin" / "python"
    subprocess.run(["uv", "pip", "install", "--python", str(py), str(wheel)], check=True, capture_output=True)
    result = subprocess.run([str(venv / "bin" / "devkit"), "--version"], capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout.startswith("devkit ")
