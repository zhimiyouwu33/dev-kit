"""Internal asset staging accepts system temp aliases while input archives remain guarded."""

import json
import tempfile
from pathlib import Path

from test_asset_docs import author_and_project as author_and_project

from devkit.cli import main


def test_receive_with_aliased_system_temp_keeps_external_archive_checks(
    tmp_path, author_and_project, monkeypatch, capsys
):
    descriptor, project, _ = author_and_project
    archive = tmp_path / "asset.zip"
    assert main(["asset", "pack", str(descriptor), str(archive)]) == 0
    sha = json.loads(capsys.readouterr().out)["sha256"]

    physical = tmp_path / "temporary"
    physical.mkdir()
    alias = tmp_path / "temp-alias"
    alias.symlink_to(physical, target_is_directory=True)
    monkeypatch.setenv("TMPDIR", str(alias))
    monkeypatch.setattr(tempfile, "tempdir", None)
    assert Path(tempfile.gettempdir()) == alias

    receive = ["--sha256", sha, "--root", str(project), "--apply"]
    external = tmp_path / "source-alias"
    external.symlink_to(tmp_path, target_is_directory=True)
    assert main(["asset", "receive", str(external / archive.name), *receive]) == 1
    assert "收件路径不能经过符号链接" in capsys.readouterr().err
    assert main(["asset", "receive", str(archive), *receive]) == 0
    assert json.loads(capsys.readouterr().out)["relation"] == "first"
    assert list(physical.iterdir()) == []
