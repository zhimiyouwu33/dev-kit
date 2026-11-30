import hashlib

from intake_fixture import authorized, cli, output


def test_bounded_manifest_and_multibyte_content(repo, tmp_path, monkeypatch):
    state = authorized(repo, tmp_path, monkeypatch)
    directory = tmp_path / "input"
    directory.mkdir()
    data = ("还款和提醒\n" * 5).encode()
    (directory / "a.md").write_bytes(data)
    (directory / "b.dat").write_bytes(b"\x00other")
    receipt = output(cli(repo, "receive", directory))
    source = receipt["id"]
    listing = output(cli(repo, "read", source, "--limit", 1))
    assert len(listing["members"]) == 1 and listing["next_offset"] == 1
    assert output(cli(repo, "read", source, "--offset", 1))["members"][0]["analysis_unread"]
    name = listing["members"][0]["path"]
    offset, text = 0, ""
    while offset is not None:
        item = output(cli(repo, "read", source, "--member", name, "--offset", offset, "--limit", 7))
        assert item["start"] == offset
        assert item["page_sha256"] == hashlib.sha256(data[offset : item["end"]]).hexdigest()
        text += item["text"]
        offset = item["next_offset"]
    assert text.encode() == data
    assert cli(repo, "read", source, "--limit", 1000).returncode
    assert cli(repo, "read", source, "--member", "../escape").returncode
    blob = next(state.rglob(hashlib.sha256(data).hexdigest()))
    blob.write_bytes(b"X" * len(data))
    assert cli(repo, "read", source, "--member", name).returncode
    blob.unlink()
    assert cli(repo, "read", source, "--member", name).returncode


def test_long_unanalyzed_source_and_corruption_block_stage(repo, tmp_path, monkeypatch):
    from test_design_readiness import pass_stage, state

    state_dir = authorized(repo, tmp_path, monkeypatch)
    source = tmp_path / "long.md"
    large = b"prefix\n" + (b"x" * (2 * 1024 * 1024)) + b"late exception\n"
    source.write_bytes(large)
    rec = output(cli(repo, "receive", source))
    name = rec["members"][0]["path"]
    assert rec["analysis"]["unread"] == [{"path": name, "reason": "analysis_size_limit"}]
    tail = output(cli(repo, "read", rec["id"], "--member", name, "--offset", len(large) - 15))
    assert tail["text"] == "late exception\n"
    (repo / "facts.md").write_text("The source is a large design with a late exception, awaiting analysis.\n")
    pass_stage(repo, 0, f'[[sources]]\nid="long"\nintake="{rec["id"]}"\n')
    blob = next(state_dir.rglob(hashlib.sha256(large).hexdigest()))
    blob.write_bytes(b"X" + large[1:])
    assert state(repo)["status"] == "blocked"
    blob.unlink()
    assert state(repo)["status"] == "blocked"
