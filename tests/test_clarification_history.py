"""Resume, merge and re-review adopted clarification histories at immutable commits."""

from brownfield_fixture import commit, git, put
from clarification_fixture import CLEAR, POLICY, STEM, WAIT, adopt, approve, edit
from test_design_readiness import BASE, decision, pass_stage, review, run, send, start, state
from test_requirement_assessment import ASSESS, INPUTS, OPT_IN, STUDY, add_topics
from test_requirements_ledger import LEDGER, item, result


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


def test_merge_cannot_drop_adoption_or_records(repo):
    legacy, adopted = adopt(repo, WAIT)
    git(repo, "checkout", "-qb", "old", legacy)
    git(repo, "merge", "--no-ff", "-s", "ours", "-m", "Drop adopted side", adopted)
    assert "历史已采用" in state(repo)["next"]
    assert "历史已采用" in run(repo, "requirements", "--id", "R1").stderr
    git(repo, "checkout", adopted, "--", STEM + ".toml")
    commit(repo, "Restore only the marker")
    assert "缺少 clarifications" in state(repo)["next"]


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
