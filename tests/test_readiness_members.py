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
