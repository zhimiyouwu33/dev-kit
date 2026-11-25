from pathlib import Path

from devkit.cli import main
from devkit.core.vendor import runtime_sources

REPO = Path(__file__).resolve().parents[1]


def test_vendor_then_check_passes(tmp_path):
    assert main(["vendor", "--root", str(tmp_path)]) == 0
    assert (tmp_path / "toolkit" / "scripts" / "docs_lint.py").is_file()
    assert not (tmp_path / "toolkit" / "scripts" / "__init__.py").exists()
    assert main(["vendor", "--root", str(tmp_path), "--check"]) == 0


def test_check_lists_changed_and_missing(tmp_path, capsys):
    main(["vendor", "--root", str(tmp_path)])
    scripts = tmp_path / "toolkit" / "scripts"
    (scripts / "docs_lint.py").write_text("# changed\n")
    (scripts / "spawn.py").unlink()
    (scripts / "mine.py").write_text("x = 1\n")
    capsys.readouterr()
    assert main(["vendor", "--root", str(tmp_path), "--check"]) == 1
    cap = capsys.readouterr()
    assert "docs_lint.py" in cap.err and "spawn.py" in cap.err
    assert "mine.py" in cap.out
    assert (scripts / "mine.py").exists()


def test_runtime_sources_exclude_init():
    assert "__init__.py" not in runtime_sources()


def test_this_repo_copy_is_current():
    assert main(["vendor", "--root", str(REPO), "--check"]) == 0
