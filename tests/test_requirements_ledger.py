import json

import pytest
from brownfield_fixture import commit, git, put
from test_design_readiness import COVER, decision, pass_stage, review, run, send, start, state

LEDGER = "docs/requirements/ledger.toml"
STAGE = f'ledger="{LEDGER}"\n' + COVER.replace(',"R2"', "").replace(', "R2"', "")


def item(ident, oid, *, status="pending", origin="user", span="0,6", source="input", member="source.txt", extra=""):
    return f'''[[items]]
id="{ident}"
origin="{origin}"
status="{status}"
summary="Candidate {ident}"
reason="Compare current owner request and older implementation."
anchors=[
  {{source="{source}", member="{member}", object="{oid}", range=[{span}], role="basis"}},
{extra}]
'''


def result(repo, *args):
    r = run(repo, "requirements", *args)
    assert not r.returncode, r.stderr
    return json.loads(r.stdout)


def test_page_delta_and_gate_share_fixed_ledger(repo):
    before = git(repo, "rev-parse", "HEAD")
    pass_stage(repo, 0, start(repo) + 'authority="user-expression"\n')
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    selected = item("R1", oid, status="selected")
    pending = item("X", oid, origin="inference")
    put(repo, LEDGER, selected + pending + item("Z", oid, status="conflict"))
    path, revision = send(repo, 1, STAGE)
    assert result(repo, "--limit", "1")["next_offset"] == 1
    assert result(repo, "--offset", "1", "--limit", "1")["rows"][0]["id"] == "X"
    assert result(repo, "--since", before)["total"] == 3
    assert run(repo, "requirements", "--limit", "0").returncode
    assert run(repo, "requirements", "--offset", "4").returncode
    assert run(repo, "requirements", "--id", "missing").returncode
    view = result(repo, "--id", "X")
    assert view["item"]["origin"] == "inference"
    assert view["anchors"]["rows"][0]["locator"] == "source.txt"
    assert view["anchors"]["rows"][0]["range"] == [0, 6]
    assert "refund/alert" not in json.dumps(view)
    audited = review(repo, path, revision, state(repo)["fingerprint"])
    decision(repo, path, audited, "approve-next")
    assert state(repo)["stage"] == "S2"
    changed = selected + pending.replace('status="pending"', 'status="deferred"') + item("T", oid)
    put(repo, LEDGER, changed)
    assert result(repo, "--since", revision)["rows"] == []
    commit(repo, "docs: revise ledger")
    assert (state(repo)["stage"], state(repo)["status"]) == ("S1", "blocked")
    delta = result(repo, "--since", revision)
    assert [(r["id"], r["change"]) for r in delta["rows"]] == [("T", "added"), ("X", "changed"), ("Z", "removed")]
    assert result(repo, "--at", revision, "--id", "Z")["item"]["status"] == "conflict"
    assert run(repo, "requirements", "--at", revision, "--since", "HEAD").returncode


@pytest.mark.parametrize(
    ("defect", "message"),
    [
        ("stale", "固定对象"),
        ("gap", "已读范围"),
        ("duplicate", "标识须唯一"),
        ("promotion", "另行确认"),
        ("scope", "selected"),
        ("false-decision", "owner-decision"),
        ("wrong-member", "成员"),
    ],
)
def test_invalid_evidence_blocks_lookup_and_s1(repo, defect, message):
    pass_stage(repo, 0, start(repo) + 'authority="user-expression"\n')
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    row = item("R1", oid, status="selected")
    stage = STAGE
    if defect == "stale":
        row = row.replace(oid, "0" * len(oid))
    elif defect == "gap":
        stage = stage.replace("0,12", "0,2],[4,12") + 'reason="pending"\neffect="defer"'
    elif defect == "duplicate":
        row += row
    elif defect == "promotion":
        row = row.replace('"user"', '"observation"')
    elif defect == "scope":
        row = row.replace('"selected"', '"conflict"')
    elif defect == "false-decision":
        extra = f'  {{source="input", member="source.txt", object="{oid}", range=[6,12], role="decision"}},\n'
        row = item("R1", oid, status="selected", origin="inference", extra=extra)
    elif defect == "wrong-member":
        row = row.replace('"source.txt"', '"bad"')
    put(repo, LEDGER, row)
    send(repo, 1, stage)
    failure = run(repo, "requirements")
    assert failure.returncode and message in failure.stderr
    assert state(repo)["status"] == "blocked" and message in state(repo)["next"]


def test_old_implementation_with_owner_decision_and_empty_selection(repo):
    source = start(repo) + 'authority="implementation"\n'
    put(repo, "decision.txt", "Retain refund.")
    pass_stage(repo, 0, source + '[[sources]]\nid="D"\npath="decision.txt"\nauthority="owner-decision"\n')
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    proof = git(repo, "rev-parse", "HEAD:decision.txt")
    block = '[[coverage]]\nsource="D"\nmember="decision.txt"\nranges=[[0,14]]\nrequirements=["R1"]\nfinding="retain"\n'
    put(repo, LEDGER, item("R1", oid, status="deferred", origin="observation"))
    path, rev = send(repo, 1, (STAGE + block).replace('["R1"]', "[]"))
    assert state(repo)["status"] == "needs-review" and result(repo)["total"] == 1
    audited = review(repo, path, rev, state(repo)["fingerprint"])
    decision(repo, path, audited, "approve-next")
    assert (state(repo)["stage"], state(repo)["status"]) == ("S1", "no-selected")
    assert "no-selected" in run(repo, "design", "inspect").stderr
    extra = f'  {{source="D", member="decision.txt", object="{proof}", range=[0,14], role="decision"}},\n'
    put(repo, LEDGER, item("R1", oid, status="selected", origin="observation", extra=extra))
    send(repo, 1, STAGE + block)
    assert state(repo)["status"] == "blocked" and result(repo, "--id", "R1")["anchors"]["total"] == 2
    assert result(repo, "--id", "R1", "--offset", "1")["anchors"]["rows"][0]["role"] == "decision"


def test_legacy_readiness_still_works(repo):
    pass_stage(repo, 0, start(repo))
    pass_stage(repo, 1, COVER)
    assert state(repo)["stage"] == "S2"
    assert "尚未启用" in run(repo, "requirements").stderr


def test_dispatch_region_requires_selected_or_shared_support(repo):
    pass_stage(repo, 0, start(repo) + 'authority="user-expression"\n')
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    put(repo, LEDGER, item("R1", oid, status="selected") + item("R2", oid, status="conflict"))
    pass_stage(repo, 1, STAGE)
    pass_stage(repo, 2, 'goal="Refund"\nboundaries="Requests"\njourney="Refund"\nfailure="Timeout"')
    region = (
        '[[areas]]\nid="assist"\nrequirements=[]\nownership="Coordination"\ncontract="Delivery"\nmaturity="outline"\n'
    )
    shared = '[[shared]]\nowner="Project"\nrequirements=["R1"]\ncontract="Refund receipt"\nparticipants=["assist"]'
    send(repo, 3, region + shared.replace('["assist"]', '["unknown"]'))
    assert state(repo)["stage"] == "S3" and state(repo)["status"] == "blocked"
    pass_stage(repo, 3, region + shared)
    assert state(repo)["status"] == "choose-area" and state(repo)["areas"] == ["assist"]


def test_page_budget_breaks_before_limit_and_all_rows_remain_reachable(repo):
    pass_stage(repo, 0, start(repo) + 'authority="user-expression"\n')
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    rows = [item(f"X{i}", oid).replace(f"Candidate X{i}", "界" * 300) for i in range(48)]
    put(repo, LEDGER, item("R1", oid, status="selected") + "".join(rows))
    send(repo, 1, STAGE)
    offset, ids = 0, []
    while offset is not None:
        page = result(repo, "--offset", str(offset), "--limit", "50")
        assert sum(len(json.dumps(row, ensure_ascii=False).encode()) for row in page["rows"]) <= 16384
        ids += [row["id"] for row in page["rows"]]
        offset = page["next_offset"]
    assert len(set(ids)) == len(ids) == 49


def test_no_selected_requirements_refuse_authorized_old_design_at_spawn(tmp_path):
    import sys

    from design_pilot import CORE, Pilot

    pilot = Pilot(tmp_path / "empty", "new", [sys.executable, "-m", "devkit"])
    pilot.setup()
    pilot.draft()
    pilot.synthetic_review()
    pilot.approve("existing approved design before opt-in")
    root = pilot.root
    approved_base = git(root, "rev-parse", "HEAD")
    index = root / "docs/INDEX.md"
    index.write_text(
        index.read_text() + "\n| docs/architecture/readiness/ | 阶段固定记录 | 审核时 | 有效 | 2026-11-30 |\n"
    )
    pass_stage(root, 0, start(root) + 'authority="implementation"\n')
    oid = git(root, "rev-parse", "HEAD:source.txt")
    put(root, LEDGER, item("I", oid, origin="inference"))
    index.write_text(index.read_text() + f"| {LEDGER} | 需求台账 | 审核时 | 有效 | 2026-11-30 |\n")
    pass_stage(root, 1, STAGE.replace('["R1"]', "[]"))
    refusal = pilot.run("spawn", CORE, "--base", approved_base, "--root", root, expected=1)
    assert "S1 no-selected" in refusal.stderr and not pilot.worktree(CORE).exists()
