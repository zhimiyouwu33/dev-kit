import subprocess
import sys
import textwrap

import pytest

from devkit import __version__
from devkit.cli import discover, main


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.strip() == f"devkit {__version__}"


def test_no_args_returns_2(capsys):
    assert main([]) == 2
    assert "devkit" in capsys.readouterr().err


def _make_package(tmp_path, monkeypatch, name, files):
    pkg = tmp_path / name
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    for fname, body in files.items():
        (pkg / fname).write_text(textwrap.dedent(body))
    monkeypatch.syspath_prepend(str(tmp_path))
    return __import__(name)


GOOD = "def register(subparsers):\n    pass\n\ndef run(args):\n    return 0\n"


def test_discover_sorted_and_skips_underscore(tmp_path, monkeypatch):
    pkg = _make_package(
        tmp_path, monkeypatch, "pkg_ok", {"zeta.py": GOOD, "alpha.py": GOOD, "_hidden.py": "raise RuntimeError"}
    )
    assert [m.__name__ for m in discover(pkg)] == ["pkg_ok.alpha", "pkg_ok.zeta"]


def test_discover_missing_run_raises(tmp_path, monkeypatch):
    pkg = _make_package(tmp_path, monkeypatch, "pkg_bad", {"broken.py": "def register(subparsers):\n    pass\n"})
    with pytest.raises(TypeError, match="pkg_bad.broken"):
        discover(pkg)


def test_python_m_devkit_version():
    result = subprocess.run([sys.executable, "-m", "devkit", "--version"], capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout.strip() == f"devkit {__version__}"
