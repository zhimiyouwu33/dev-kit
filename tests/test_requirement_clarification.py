"""Exercise v1 through committed stages, CLI lookup and real Git merges."""

import pytest
from brownfield_fixture import commit, git, put
from test_design_readiness import BASE, decision, pass_stage, review, run, send, start, state
from test_requirement_assessment import ASSESS, INPUTS, OPT_IN, STUDY, add_topics, submit
from test_requirements_ledger import LEDGER, item, result

POLICY = 'clarification_policy="v1"\n'
CLEAR = '[[clarifications]]\nrequirements=["R1","OLD"]\nstatus="not-needed"\nreason="Written brief covers returns."\n'
WAIT = CLEAR.replace("not-needed", "awaiting-user").replace("Written brief covers returns.", "Retain overdue orders?")
WAIT += 'scope="global"\n'
STEM = BASE + "/s1"


def edit(repo, path, old, new):
    text = (repo / path).read_text()
    assert old in text
    put(repo, path, text.replace(old, new))


def adopt(repo, disposition=CLEAR):
    stem, legacy = submit(repo)
    edit(repo, stem + ".toml", 'assessment="', POLICY + 'assessment="')
    put(repo, ASSESS, STUDY + disposition)
    return legacy, commit(repo, "Adopt clarification policy")


def approve(repo):
    candidate = git(repo, "rev-parse", "HEAD")
    review(repo, STEM, candidate, state(repo)["fingerprint"])
    reviewed = add_topics(repo, STEM, [("Q1", "pass"), ("Q2", "pass")])
    decision(repo, STEM, reviewed, "approve-next")


def test_adoption_keeps_legacy_receipt_and_clear_group_needs_no_interview(repo):
    pass_stage(repo, 0, start(repo) + 'authority="user-expression"\n')
    assert state(repo)["defaults"] == {"clarification_policy": "v1"}
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    put(repo, LEDGER, item("R1", oid, status="selected") + item("OLD", oid, status="superseded"))
    put(repo, ASSESS, STUDY)
    send(repo, 1, OPT_IN, inputs=INPUTS)
    approve(repo)
    legacy = git(repo, "rev-parse", "HEAD")
    assert state(repo)["clarification_gate"] == "legacy-unverified"
    assert result(repo, "--id", "OLD")["item"]["clarification_status"] == "legacy-unverified"
    edit(repo, STEM + ".toml", 'assessment="', POLICY + 'assessment="')
    put(repo, ASSESS, STUDY + CLEAR)
    commit(repo, "Adopt v1 for the next review")
    assert state(repo)["status"] == "blocked"
    for suffix in ("-review.toml", "-decision.toml"):
        (repo / (STEM + suffix)).unlink()
    commit(repo, "Retire obsolete review and approval")
    approve(repo)
    gate = state(repo)
    assert (gate["stage"], gate["clarification_gate"]) == ("S2", "v1-passed")
    assert result(repo, "--at", legacy, "--id", "R1")["item"]["clarification_status"] == "legacy-unverified"
    edit(repo, ASSESS, "Written brief", "Revised brief")
    commit(repo, "Change only the clarification basis")
    assert state(repo)["status"] == "blocked"
    assert state(repo)["clarification_gate"] == "pending"


def test_unanswered_draft_survives_new_session_and_rejects_even_matching_approval(repo, tmp_path):
    _, clear = adopt(repo)
    put(repo, ASSESS, STUDY + WAIT)
    pending = commit(repo, "Record an unanswered question")
    gate = state(repo)
    assert (gate["stage"], gate["status"], gate["awaiting_count"]) == ("S1", "awaiting-user", 2)
    # Forge even the structurally correct fingerprints using the ordinary review artifacts.
    from devkit.runtime import design_readiness
    from devkit.runtime.design_inputs import inventory

    review(repo, STEM, pending, gate["fingerprint"])
    reviewed = add_topics(repo, STEM, [("Q1", "pass"), ("Q2", "pass")])
    files = inventory(repo, reviewed)
    pins = {
        p: files[p][1]
        for p in (
            "facts.md",
            "source.txt",
            BASE + "/s0.toml",
            BASE + "/s0-review.toml",
            BASE + "/s0-findings.md",
            BASE + "/s0-decision.toml",
            STEM + ".toml",
            LEDGER,
            ASSESS,
        )
    }
    assert design_readiness.fingerprint(pins) == gate["fingerprint"]
    pins.update({p: files[p][1] for p in (STEM + "-review.toml", STEM + "-findings.md")})
    put(
        repo,
        STEM + "-decision.toml",
        f'owner="F"\nbasis="whole phase"\nreview_revision="{reviewed}"\ndecision="approve-next"\n'
        f'review_fingerprint="{design_readiness.fingerprint(pins)}"\n',
    )
    commit(repo, "Insert phase approval before receiving an answer")
    cold = tmp_path / "cold"
    git(repo, "clone", "-q", str(repo), str(cold))
    assert state(cold)["status"] == "awaiting-user"
    assert run(cold, "design", "inspect").returncode
    assert run(cold, "design", "readiness").returncode
    assert result(cold, "--id", "R1")["clarification"]["reason"] == "Retain overdue orders?"
    delta = result(cold, "--since", clear, "--limit", "1")
    assert (delta["total"], delta["next_offset"]) == (2, 1)
    assert delta["rows"][0]["previous_clarification"] == "not-needed"
    assert delta["rows"][0]["clarification_status"] == "awaiting-user"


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


def test_merge_cannot_drop_adoption_or_records(repo):
    legacy, adopted = adopt(repo, WAIT)
    git(repo, "checkout", "-qb", "old", legacy)
    git(repo, "merge", "--no-ff", "-s", "ours", "-m", "Drop adopted side", adopted)
    assert "历史已采用" in state(repo)["next"]
    assert "历史已采用" in run(repo, "requirements", "--id", "R1").stderr
    git(repo, "checkout", adopted, "--", STEM + ".toml")
    commit(repo, "Restore only the marker")
    assert "缺少 clarifications" in state(repo)["next"]


def decision_batch(repo, decision_path="decision.txt"):
    source = start(repo) + 'authority="user-expression"\n'
    put(repo, decision_path, "Revise R1. Reject OLD. Postpone TASK.")
    pass_stage(repo, 0, source + f'[[sources]]\nid="D"\npath="{decision_path}"\nauthority="owner-decision"\n')
    basis = git(repo, "rev-parse", "HEAD:source.txt")
    proof = git(repo, "rev-parse", "HEAD:" + decision_path)
    ledger, clarifications = "", ""
    for key, status, span in (("R1", "selected", "0,10"), ("OLD", "rejected", "11,22"), ("TASK", "deferred", "23,37")):
        fields = f'source="D",member="{decision_path}",object="{proof}",range=[{span}]'
        ledger += item(key, basis, status=status, extra="{" + fields + ',role="decision"},\n')
        outcome = "deferred" if key == "TASK" else "resolved"
        clarifications += f'[[clarifications]]\nrequirements=["{key}"]\nstatus="{outcome}"\n'
        clarifications += 'reason="Apply the specific signed instruction."\ndecision={' + fields + "}\n"
        if outcome == "deferred":
            clarifications += 'scope="local"\nstage="S4"\nowner="Returns"\nimpact="Local follow-up only."\n'
    put(repo, LEDGER, ledger)
    put(repo, ASSESS, STUDY.replace('["R1","OLD"]', '["R1","OLD","TASK"]') + clarifications)
    extra = f'[[coverage]]\nsource="D"\nmember="{decision_path}"\nranges=[[0,37]]\n'
    extra += 'requirements=["R1"]\nfinding="Decisions"\n'
    return send(repo, 1, POLICY + OPT_IN + extra, inputs=INPUTS)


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


def test_merge_cannot_drop_the_whole_pending_item_with_its_ledger_row(repo):
    _, adopted = adopt(repo)
    git(repo, "switch", "-qc", "question")
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    put(repo, LEDGER, (repo / LEDGER).read_text() + item("NEW", oid))
    edit(repo, ASSESS, '[[assessments]]\nrequirements=["R1","OLD"]', '[[assessments]]\nrequirements=["R1","OLD","NEW"]')
    put(repo, ASSESS, (repo / ASSESS).read_text() + WAIT.replace('["R1","OLD"]', '["NEW"]'))
    question = commit(repo, "New material owner question")
    assert state(repo)["status"] == "awaiting-user"
    git(repo, "switch", "-qc", "omit", adopted)
    git(repo, "merge", "--no-ff", "-s", "ours", "-m", "Keep earlier adopted tree", question)
    assert "澄清 ID 已丢失" in state(repo)["next"]
    assert "澄清 ID 已丢失" in run(repo, "requirements").stderr


def test_reverting_the_entire_assessment_cannot_replay_an_older_approval(repo):
    adopt(repo)
    approve(repo)
    accepted = git(repo, "rev-parse", "HEAD")
    put(repo, ASSESS, STUDY + CLEAR.replace("Written brief", "Revised terms"))
    commit(repo, "Revise the claimed basis for not interviewing")
    git(repo, "checkout", accepted, "--", ASSESS)
    commit(repo, "Restore previously approved bytes")
    assert state(repo)["status"] == "blocked"
    assert "重新独审" in state(repo)["next"]


def test_pending_issue_on_another_parent_cannot_be_relabelled_without_a_decision(repo):
    _, base = adopt(repo)
    git(repo, "switch", "-qc", "ask")
    put(repo, ASSESS, STUDY + WAIT)
    commit(repo, "Ask the global question")
    put(repo, ASSESS, STUDY + WAIT.replace('scope="global"', 'scope="local"'))
    question = commit(repo, "Call it local with the same unanswered question")
    git(repo, "switch", "-qc", "omit", base)
    git(repo, "merge", "--no-ff", "-s", "ours", "-m", "Keep pre-question dispositions", question)
    edit(repo, LEDGER, 'status="superseded"', 'status="rejected"')
    commit(repo, "Drop the old option from the proposed scope")
    assert (state(repo)["stage"], state(repo)["status"]) == ("S1", "blocked")
    for args in ((), ("--id", "OLD"), ("--id", "R1"), ("--since", base)):
        report = run(repo, "requirements", *args)
        assert report.returncode and "待答问题" in report.stderr
    assert result(repo, "--at", base, "--id", "R1")["item"]["clarification_status"] == "not-needed"


def test_relation_only_changes_find_both_endpoints_without_unrelated_ids(repo):
    decision_batch(repo)
    base = git(repo, "rev-parse", "HEAD")
    edit(repo, ASSESS, 'kind="supersedes"', 'kind="withdraws"')
    commit(repo, "Record withdrawal instead of replacement")
    delta = result(repo, "--since", base)
    assert [(r["id"], r["change"]) for r in delta["rows"]] == [("OLD", "changed"), ("R1", "changed")]
    assert result(repo, "--id", "OLD", "--section", "relations")["relations"]["rows"][0]["kind"] == "withdraws"


def test_incremental_s0_decision_invalidates_upstream_and_downstream_signatures(repo):
    _, clear = adopt(repo)
    approve(repo)
    earlier = git(repo, "rev-parse", "HEAD")
    assert state(repo)["stage"] == "S2"
    wait_r1 = WAIT.replace('["R1","OLD"]', '["R1"]')
    put(repo, ASSESS, STUDY + CLEAR.replace('["R1","OLD"]', '["OLD"]') + wait_r1)
    commit(repo, "Reopen one material question")
    assert state(repo)["status"] == "awaiting-user"
    prior_basis = git(repo, "rev-parse", earlier + ":source.txt")
    s0 = BASE + "/s0"
    new_source = '[[sources]]\nid="answer"\npath="answer.txt"\nauthority="owner-decision"\n'
    put(repo, "answer.txt", "Keep overdue returns.")
    put(repo, s0 + ".toml", (repo / (s0 + ".toml")).read_text() + new_source)
    added = commit(repo, "Register one new signed reply")
    assert (state(repo)["stage"], state(repo)["status"]) == ("S0", "blocked")
    assert git(repo, "rev-parse", added + ":source.txt") == prior_basis
    review(repo, s0, added, state(repo)["fingerprint"])
    decision(repo, s0, git(repo, "rev-parse", "HEAD"), "approve-next")
    assert (state(repo)["stage"], state(repo)["status"]) == ("S1", "blocked")
    proof = git(repo, "rev-parse", "HEAD:answer.txt")
    fields = f'source="answer",member="answer.txt",object="{proof}",range=[0,21]'
    original = (repo / LEDGER).read_text()
    edit(repo, LEDGER, original, original.replace("\n]", "\n{" + fields + ',role="decision"},\n]', 1))
    note = (
        '[[coverage]]\nsource="answer"\nmember="answer.txt"\nranges=[[0,21]]\nrequirements=["R1"]\nfinding="Retain."\n'
    )
    put(repo, STEM + ".toml", (repo / (STEM + ".toml")).read_text() + note)
    old_clear = CLEAR.replace('["R1","OLD"]', '["OLD"]')
    changed = CLEAR.replace('["R1","OLD"]', '["R1"]').replace("not-needed", "resolved")
    put(repo, ASSESS, STUDY + old_clear + changed + "decision={" + fields + "}\n")
    commit(repo, "Bind only R1 to the new answer")
    assert state(repo)["status"] == "blocked"
    delta = result(repo, "--since", earlier)["rows"]
    assert [(r["id"], r["clarification_status"]) for r in delta] == [("R1", "resolved")]
    approve(repo)
    assert state(repo)["clarification_gate"] == "v1-passed"
    assert result(repo, "--at", clear, "--id", "OLD")["item"]["clarification_status"] == "not-needed"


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


def test_unrelated_merge_preserves_approved_v1_stage(repo):
    original = git(repo, "rev-parse", "HEAD")
    adopt(repo)
    approve(repo)
    git(repo, "switch", "-qc", "maintenance", original)
    put(repo, "unrelated.txt", "Small maintenance ticket")
    change = commit(repo, "Unrelated maintenance")
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "--no-ff", "-m", "Integrate maintenance", change)
    assert state(repo)["clarification_gate"] == "v1-passed"
    assert state(repo)["stage"] == "S2"
