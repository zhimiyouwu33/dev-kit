import json
import zipfile

import pytest
from intake_fixture import authorized, cli, output
from test_design_readiness import pass_stage, send, state


@pytest.mark.parametrize("kind", ["public", "private-file", "directory", "zip"])
def test_coverage_matches_exact_member_in_the_selected_source(repo, tmp_path, monkeypatch, kind):
    authorized(repo, tmp_path, monkeypatch)
    text = "退款后保留记录。"
    member = "brief.md"
    size = len(text.encode())
    (repo / "facts.md").write_text("项目负责人提出留存退款记录。")
    if kind == "public":
        (repo / member).write_text(text)
        source = f'path="{member}"'
    else:
        raw = tmp_path / "incoming"
        if kind == "private-file":
            raw.write_text(text)
            member = ""
        elif kind == "directory":
            raw.mkdir()
            (raw / member).write_text(text)
        else:
            raw = raw.with_suffix(".zip")
            with zipfile.ZipFile(raw, "w") as archive:
                archive.writestr(member, text)
        received = output(cli(repo, "receive", raw))
        assert [item["path"] for item in received["members"] if item["kind"] == "file"] == [member]
        page = output(cli(repo, "read", received["id"], "--member", member))
        assert page["text"] == text and page["start"] == 0 and page["end"] == size
        source = f'intake="{received["id"]}"'
    pass_stage(repo, 0, f'[[sources]]\nid="S"\n{source}')

    def coverage(selector):
        return (
            'requirements=["R"]\n[[coverage]]\nsource="S"\n' + selector + f"\nranges=[[0,{size}]]\n"
            'requirements=["R"]\nfinding="退款后保留记录"\n'
        )

    wrong = "brief.md" if member == "" else ""
    for selector in ("", "member=7", "member=[]", 'member="../brief.md"', "member=" + json.dumps(wrong)):
        send(repo, 1, coverage(selector))
        observed = state(repo)
        assert (observed["stage"], observed["status"]) == ("S1", "blocked"), selector
    pass_stage(repo, 1, coverage("member=" + json.dumps(member)))
    assert state(repo)["stage"] == "S2"


def test_authorized_s0_from_private_receipt_recovers_uncommitted_inputs(repo, tmp_path, monkeypatch):
    from brownfield_fixture import git, put

    authorized(repo, tmp_path, monkeypatch)
    raw = tmp_path / "unpublished.md"
    raw.write_text("An appendix is missing; two sources disagree about cancellation.")
    received = cli(repo, "receive", raw)
    assert "登记这一步" in received.stdout and "若只问看看资料" in received.stdout
    receipt = output(received)
    assert receipt["status"] == "received"
    assert "S0" in receipt["design_intake_hint"] and "classify" in receipt["design_intake_hint"]
    bad_plan = tmp_path / "bad-plan.json"
    bad_plan.write_text("{}")
    assert cli(repo, "classify", receipt["id"], "--file", bad_plan).returncode
    assert state(repo)["status"] == "not-enabled"
    record = "docs/architecture/readiness/s0.toml"
    note = "docs/architecture/intake-note.md"
    index = "docs/INDEX.md"
    put(repo, note, "Missing appendix; cancellation claims conflict. The reviewer will check the private source.")
    put(repo, record, f'author="owner"\ninputs=["{note}"]\n[[sources]]\nid="design"\nintake="{receipt["id"]}"\n')
    with (repo / index).open("a") as f:
        f.write(f"\n| {record} | 送审依据 | 核收 | 有效 | 2026-11-30 |\n")
    dirty = repo / "unrelated.tmp"
    dirty.write_text("keep")
    for staged in (False, True):
        if staged:
            git(repo, "add", record, note, index, dirty.name)
        before = git(repo, "status", "--porcelain")
        draft = state(repo)
        assert draft["status"] == "uncommitted" and draft["stage"] == "S0"
        assert draft["actor"] == "获准登记本次资料的项目写者" and "needs-review" in draft["next"]
        assert not draft.get("fingerprint") and git(repo, "status", "--porcelain") == before
    git(repo, "commit", "-qm", "docs: submit scoped S0", "--", record, note, index)
    submitted = state(repo)
    assert submitted["status"] == "needs-review" and submitted["actor"] == "独立审核人"
    assert git(repo, "status", "--porcelain") == "A  unrelated.tmp"
