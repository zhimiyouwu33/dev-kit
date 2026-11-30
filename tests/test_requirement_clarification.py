"""Validate clarification dispositions, decision authority and requirement queries."""

import pytest
from brownfield_fixture import commit, git, put
from clarification_fixture import CLEAR, POLICY, STEM, adopt, approve, decision_batch, edit
from test_design_readiness import BASE, pass_stage, run, send, start, state
from test_requirement_assessment import ASSESS, INPUTS, OPT_IN, STUDY
from test_requirements_ledger import LEDGER, item, result


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (("not-needed", "resolved"), "decision"),
        (("not-needed", "unknown"), "status"),
        (('["R1","OLD"]', '["X"]'), "未知"),
        (('["R1","OLD"]', '["R1"]'), "每个需求"),
        ((CLEAR, CLEAR + CLEAR), "重复"),
        ((CLEAR, ""), "缺少 clarifications"),
    ],
)
def test_invalid_disposition_refuses_both_gate_and_index(repo, change, message):
    adopt(repo, CLEAR.replace(*change))
    assert message in state(repo)["next"]
    assert message in run(repo, "requirements").stderr


def test_actual_owner_revision_rejection_and_deferral(repo):
    decision_batch(repo)
    approve(repo)
    assert state(repo)["stage"] == "S2"
    for key, span in (("R1", [0, 10]), ("OLD", [11, 22]), ("TASK", [23, 37])):
        view = result(repo, "--id", key)
        proof = view["clarification"]["decision"]
        assert {**proof, "role": "decision"} == {
            k: v for k, v in view["anchors"]["rows"][1].items() if k in {*proof, "role"}
        }
        assert proof["range"] == span
    assert result(repo, "--id", "TASK")["clarification"]["stage"] == "S4"


@pytest.mark.parametrize(
    ("path", "old", "new", "message"),
    [
        (ASSESS, "range=[0,10]", "range=[11,22]", "未匹配"),
        (ASSESS, 'source="D"', 'source="missing"', "未匹配"),
        (ASSESS, 'scope="local"', 'scope="global"', "局部"),
        (ASSESS, 'owner="Returns"', 'owner=""', "owner"),
        (LEDGER, 'status="deferred"', 'status="pending"', "不一致"),
        (BASE + "/s0.toml", 'authority="owner-decision"', 'authority="user-expression"', "owner-decision"),
    ],
)
def test_decision_must_match_scope_and_original_owner_anchor(repo, path, old, new, message):
    decision_batch(repo)
    edit(repo, path, old, new)
    commit(repo, "Mismatch the claimed disposition")
    assert message in run(repo, "requirements").stderr
    assert state(repo)["status"] == "blocked"


def test_stage_authorization_cannot_be_the_underlying_decision(repo):
    # Readiness already blocks internal stage records as S0 inputs. A scoped
    # lookup validates S1 independently and must refuse the same substitution.
    decision_batch(repo)
    path = BASE + "/s3-decision.toml"
    git(repo, "mv", "decision.txt", path)
    for name in (BASE + "/s0.toml", STEM + ".toml", LEDGER, ASSESS):
        edit(repo, name, "decision.txt", path)
    commit(repo, "Claim a phase record as an owner decision")
    assert state(repo)["status"] == "blocked"
    assert "阶段批准" in run(repo, "requirements", "--id", "R1").stderr


def test_no_selection_remains_in_s1(repo):
    adopt(repo)
    edit(repo, STEM + ".toml", '["R1"]', "[]")
    edit(repo, LEDGER, 'status="selected"', 'status="rejected"')
    commit(repo, "No items selected this round")
    approve(repo)
    assert (state(repo)["stage"], state(repo)["status"]) == ("S1", "no-selected")


def test_relation_only_changes_find_both_endpoints_without_unrelated_ids(repo):
    decision_batch(repo)
    base = git(repo, "rev-parse", "HEAD")
    edit(repo, ASSESS, 'kind="supersedes"', 'kind="withdraws"')
    commit(repo, "Record withdrawal instead of replacement")
    delta = result(repo, "--since", base)
    assert [(r["id"], r["change"]) for r in delta["rows"]] == [("OLD", "changed"), ("R1", "changed")]
    assert result(repo, "--id", "OLD", "--section", "relations")["relations"]["rows"][0]["kind"] == "withdraws"


def test_private_owner_decision_is_checked_before_exposing_disposition(repo, tmp_path, monkeypatch):
    import hashlib

    from intake_fixture import authorized, cli, output

    authorized(repo, tmp_path, monkeypatch)
    answer = tmp_path / "answer"
    answer.write_bytes(b"Retain the private exception.")
    oid = hashlib.sha256(answer.read_bytes()).hexdigest()
    end = answer.stat().st_size
    receipt = output(cli(repo, "receive", answer))["id"]
    sources = start(repo) + 'authority="user-expression"\n'
    sources += f'[[sources]]\nid="owner"\nintake="{receipt}"\nauthority="owner-decision"\n'
    pass_stage(repo, 0, sources)
    basis = git(repo, "rev-parse", "HEAD:source.txt")
    ref = f'source="owner",member="",object="{oid}",range=[0,{end}]'
    put(repo, LEDGER, item("R1", basis, status="selected", extra="{" + ref + ',role="decision"},\n'))
    study = STUDY.partition("[[relations]]")[0].replace('["R1","OLD"]', '["R1"]')
    outcome = CLEAR.replace('["R1","OLD"]', '["R1"]').replace("not-needed", "resolved")
    put(repo, ASSESS, study + outcome + "decision={" + ref + "}\n")
    covered = f'[[coverage]]\nsource="owner"\nmember=""\nranges=[[0,{end}]]\nrequirements=["R1"]\nfinding="Confirmed."'
    send(repo, 1, POLICY + OPT_IN + covered, inputs=INPUTS)
    assert result(repo, "--id", "R1")["clarification"]["decision"]["object"] == oid
    clone = tmp_path / "copy"
    git(repo, "clone", "-q", str(repo), str(clone))
    for args in (("--id", "R1"), ("--since", "HEAD~1")):
        denied = run(clone, "requirements", *args)
        assert denied.returncode and not denied.stdout
        assert "当前收件权限域" in denied.stderr


def test_local_followup_can_be_deferred_for_an_otherwise_selected_requirement(repo):
    decision_batch(repo)
    edit(
        repo,
        ASSESS,
        'requirements=["R1"]\nstatus="resolved"',
        'requirements=["R1"]\nstatus="deferred"\n'
        'scope="local"\nstage="S4"\nowner="Returns"\nimpact="R1 is selected. Only local display wording waits."',
    )
    commit(repo, "Defer one local detail on a selected requirement")
    assert state(repo)["status"] == "needs-review"
    view = result(repo, "--id", "R1")
    assert (view["item"]["status"], view["clarification"]["status"]) == ("selected", "deferred")
