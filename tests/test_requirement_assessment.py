"""An installed workflow may add judgements without changing older ledgers or authorizations."""

import json

import pytest
from brownfield_fixture import commit, git, put
from test_design_readiness import BASE, decision, pass_stage, review, run, send, start, state
from test_requirements_ledger import LEDGER, STAGE, item, result

ASSESS = "docs/requirements/assessment.toml"
INPUTS = ("facts.md", ASSESS)
OPT_IN = f'assessment="{ASSESS}"\n' + STAGE
STUDY = """[[assessments]]
requirements=["R1","OLD"]
goal="Find and return a repair order."
value="Retain the ability to return overdue items."
constraints="Use existing identifiers."
feasibility="The original register retains open orders."
cost="Adapt a single lookup."
risk="Earlier automated closure loses the order."
verification="Try returning an order after seven days."
recommendation="Keep manual return and supersede automated closure."
reconsider_if="A signed rule changes retention."
reuse="adapt"
reuse_reason="Existing register can perform the lookup."
evidence=["facts.md"]
[[relations]]
source="R1"
target="OLD"
kind="supersedes"
"""


def submit(repo):
    pass_stage(repo, 0, start(repo) + 'authority="user-expression"\n')
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    put(repo, LEDGER, item("R1", oid, status="selected") + item("OLD", oid, status="superseded"))
    put(repo, ASSESS, STUDY)
    return send(repo, 1, OPT_IN, inputs=INPUTS)


def add_topics(repo, stem, topics):
    path = stem + "-review.toml"
    text = (repo / path).read_text()
    for name, outcome in topics:
        text += f'[[topics]]\nid="{name}"\nresult="{outcome}"\ncounterexample="Verify the overdue exception."\n'
        text += f'evidence=["{stem}-findings.md"]\n'
    put(repo, path, text)
    return commit(repo, "docs: add distinct review findings")


def test_assessment_is_queryable_and_binds_reviews(repo):
    stem, rev = submit(repo)
    detail = result(repo, "--id", "R1")
    assert detail["assessment"]["reuse"] == "adapt"
    assert result(repo, "--id", "R1", "--section", "relations")["relations"]["rows"] == [
        {"source": "R1", "target": "OLD", "kind": "supersedes"},
    ]
    evidence = result(repo, "--id", "OLD", "--section", "evidence")["evidence"]["rows"]
    assert evidence == [{"path": "facts.md", "object": git(repo, "rev-parse", rev + ":facts.md")}]
    assert run(repo, "requirements", "--section", "evidence").returncode
    original_fp = state(repo)["fingerprint"]
    review(repo, stem, rev, original_fp)
    assert "topics" in state(repo)["next"]
    add_topics(repo, stem, [("Q1", "pass"), ("Q2", "revise")])
    assert state(repo)["status"] == "blocked"
    path = stem + "-review.toml"
    text = (repo / path).read_text()
    put(repo, path, text.replace('result="revise"', 'result="pass"'))
    fixed = commit(repo, "docs: correct second topic")
    decision(repo, stem, fixed, "approve-next")
    assert state(repo)["stage"] == "S2"
    put(repo, ASSESS, STUDY.replace("Adapt a single lookup.", "Use the new lookup interface."))
    commit(repo, "docs: change only judgement assumptions")
    assert result(repo, "--since", rev)["total"] == 0
    assert state(repo)["status"] == "blocked" and state(repo)["fingerprint"] != original_fp


@pytest.mark.parametrize(
    ("defect", "expected"),
    [
        ("orphan", "需求关系"),
        ("missing", "处置缺少"),
        ("bad-source", "未知 S0"),
        ("alias", "单独列入"),
        ("omitted", "每个台账条目"),
        ("self", "自身"),
        ("evidence", "实际文件"),
    ],
)
def test_bad_study_blocks_gate(repo, defect, expected):
    submit(repo)
    edits = {
        "orphan": ('target="OLD"', 'target="GONE"'),
        "missing": ('kind="supersedes"', 'kind="merged-from"'),
        "bad-source": ("[[relations]]", 'sources=["unlisted"]\n[[relations]]'),
        "alias": ('evidence=["facts.md"]', f'evidence=["{ASSESS}"]'),
        "omitted": ('requirements=["R1","OLD"]', 'requirements=["R1"]'),
        "self": ('target="OLD"', 'target="R1"'),
        "evidence": ('evidence=["facts.md"]', 'evidence=["absent.md"]'),
    }
    before, after = edits[defect]
    put(repo, ASSESS, STUDY.replace(before, after))
    commit(repo, "docs: introduce invalid judgement")
    gate = state(repo)
    assert gate["status"] == "blocked" and expected in gate["next"]


def test_adopted_record_cannot_downgrade_after_merge_or_deletion(repo):
    previous = git(repo, "rev-parse", "HEAD")
    stem, _ = submit(repo)
    adopted = git(repo, "rev-parse", "HEAD")
    git(repo, "checkout", "-q", "-b", "legacy", previous)
    git(repo, "merge", "--no-ff", "-s", "ours", "-m", "Keep legacy tree", adopted)
    assert state(repo)["status"] == "needs-material"
    git(repo, "checkout", adopted, "--", BASE, "source.txt", "facts.md", LEDGER)
    put(repo, stem + ".toml", (repo / (stem + ".toml")).read_text().replace(f'assessment="{ASSESS}"\n', ""))
    commit(repo, "docs: restore older gate without the adopted study")
    assert "历史已采用" in state(repo)["next"]
    assert "历史已采用" in run(repo, "requirements", "--id", "R1").stderr
    assert run(repo, "design", "inspect").returncode
    assert result(repo, "--at", adopted, "--id", "R1")["assessment"]["reuse"] == "adapt"


def test_private_dependencies_of_a_public_judgement(repo, tmp_path, monkeypatch):
    from intake_fixture import authorized, cli, output

    authorized(repo, tmp_path, monkeypatch)
    raw = tmp_path / "private"
    raw.write_text("unreleased")
    receipt = output(cli(repo, "receive", raw))
    src = start(repo) + 'authority="user-expression"\n'
    src += f'[[sources]]\nid="restricted"\nintake="{receipt["id"]}"\nauthority="implementation"'
    pass_stage(repo, 0, src)
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    put(repo, LEDGER, item("R1", oid, status="selected") + item("OLD", oid, status="superseded"))
    put(repo, ASSESS, STUDY.replace("[[relations]]", 'sources=["restricted"]\n[[relations]]'))
    send(
        repo,
        1,
        OPT_IN + '[[coverage]]\nsource="restricted"\nmember=""\nranges=[[0,10]]\nrequirements=[]\nfinding="observed"',
        inputs=INPUTS,
    )
    view = result(repo, "--id", "R1")
    assert "unreleased" not in json.dumps(view) and receipt["id"] not in json.dumps(view)
    clone = tmp_path / "clone"
    git(repo, "clone", "-q", str(repo), str(clone))
    denied = run(clone, "requirements", "--id", "R1")
    assert denied.returncode and not denied.stdout
    assert "当前收件权限域没有这个来源号" in denied.stderr
