import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "src" / "devkit" / "templates" / "project"

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="需要 uv")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    subprocess.run(["uv", "build", "--out-dir", str(out), str(ROOT)], check=True, capture_output=True)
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


def test_wheel_installs_and_runs(built, tmp_path):
    wheel = next(built.glob("*.whl"))
    venv = tmp_path / "venv"
    subprocess.run(["uv", "venv", "--python", sys.executable, str(venv)], check=True, capture_output=True)
    py = venv / "bin" / "python"
    subprocess.run(["uv", "pip", "install", "--python", str(py), str(wheel)], check=True, capture_output=True)
    result = subprocess.run([str(venv / "bin" / "devkit"), "--version"], capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout.startswith("devkit ")
