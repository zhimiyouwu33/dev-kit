"""Build S1 clarification records using the standard project fixtures."""

from brownfield_fixture import commit, git, put
from test_design_readiness import BASE, decision, pass_stage, review, send, start, state
from test_requirement_assessment import ASSESS, INPUTS, OPT_IN, STUDY, add_topics, submit
from test_requirements_ledger import LEDGER, item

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
