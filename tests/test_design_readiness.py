import json
import subprocess
import sys

from brownfield_fixture import commit, git, put

BASE = "docs/architecture/readiness"
COVER = """requirements = ["R1","R2"]
[[coverage]]
source = "input"
member = "source.txt"
ranges = [[0,12]]
requirements = ["R1", "R2"]
finding = "Refund plus an independent notification are required."
"""


def run(root, *argv):
    return subprocess.run([sys.executable, "-m", "devkit", *argv, "--root", str(root)], capture_output=True, text=True)


def state(root, *args):
    r = run(root, "design", "readiness", *args)
    return json.loads(r.stdout)


def send(root, stage, body, area=None, *, inputs=("facts.md",)):
    stem = f"{BASE}/" + (f"areas/{area}/" if area else "") + f"s{stage}"
    put(root, f"{stem}.toml", f'author = "Planner"\ninputs={json.dumps(inputs)}\n' + body)
    return stem, commit(root, f"docs: submit stage {stage}")


def review(root, path, revision, fp, *, result="pass", who="QA"):
    evidence = path + "-findings.md"
    put(root, evidence, "Checked refund triggers against source and its timeout exception.\n")
    put(
        root,
        path + "-review.toml",
        f'revision="{revision}"\nfingerprint="{fp}"\nreviewer="{who}"\nresult="{result}"\nevidence=["{evidence}"]\n',
    )
    return commit(root, f"docs: {who} reviewed {path}")


def decision(root, path, reviewed, action):
    args = ["--area", path.split("/areas/")[1].removesuffix("/s4")] if "/areas/" in path else []
    review_fp = state(root, *args)["review_fingerprint"]
    put(
        root,
        path + "-decision.toml",
        f'owner="F"\nbasis="Fixture decision after reading independent findings"\n'
        f'review_revision="{reviewed}"\nreview_fingerprint="{review_fp}"\ndecision="{action}"\n',
    )
    return commit(root, f"docs: record {action}")


def pass_stage(root, stage, body, area=None, *, inputs=("facts.md",)):
    args = ["--area", area] if area else []
    path, rev = send(root, stage, body, area, inputs=inputs)
    s = state(root, *args)
    assert (s["stage"], s["status"]) == (f"S{stage}", "needs-review"), s
    audited = review(root, path, rev, s["fingerprint"])
    assert state(root, *args)["status"] == "needs-decision"
    decision(root, path, audited, "approve-next")


def start(root):
    put(root, "source.txt", "refund/alert")
    put(root, "facts.md", "Source owner specified refunds and alerts at intake, confirmed during the review.\n")
    return '[[sources]]\nid="input"\npath="source.txt"\n'


def test_navigation_requires_actual_order_and_verdict(repo):
    assert state(repo)["status"] == "not-enabled"
    path, rev = send(repo, 0, start(repo))
    fp = state(repo)["fingerprint"]
    review(repo, path, rev, fp, who="PLANNER")
    assert state(repo)["status"] == "blocked"
    for outcome in ["revise", "insufficient", "blocked"]:
        bad = review(repo, path, rev, fp, result=outcome)
        decision(repo, path, bad, "approve-next")
        assert state(repo)["status"] == outcome
    good = review(repo, path, rev, fp)
    # Old approval referring to the previous rejected review is stale.
    assert state(repo)["status"] == "blocked"
    for choice in ["discuss", "second-opinion", "defer"]:
        decision(repo, path, good, choice)
        assert state(repo)["status"] == choice
    decision(repo, path, good, "approve-next")
    assert state(repo)["stage"] == "S1"
    assert run(repo, "design", "approve", "--decision", "skip stages").returncode
    send(repo, 1, COVER.replace("0,12", "0,8"))
    assert "reason" in state(repo)["next"]
    put(repo, "source.txt", "updated text")
    commit(repo, "docs: new source")
    assert (state(repo)["stage"], state(repo)["status"]) == ("S0", "blocked")
    git(repo, "rm", "-r", BASE)
    commit(repo, "docs: delete readiness")
    assert state(repo)["status"] == "needs-material"
    assert "S0" in run(repo, "design", "inspect").stderr


def test_each_area_opens_separately_and_cold_brief_uses_same_gate(repo):
    pass_stage(repo, 0, start(repo))
    pass_stage(repo, 1, COVER)
    pass_stage(
        repo,
        2,
        'goal="Refund"\nboundaries="Payments and alerts"\njourney="Submit a refund"\nfailure="Reject duplicate"\n'
        '[[questions]]\nquestion="Retention?"\nowner="F"\nscope="notify"\nblocking=true\n',
    )
    pass_stage(
        repo,
        3,
        '[[areas]]\nid="refund"\nrequirements=["R1"]\n'
        'ownership="Funds"\ncontract="Publish refund"\nmaturity="detailed"\n'
        '[[areas]]\nid="notify"\nrequirements=["R2"]\n'
        'ownership="Alerts"\ncontract="Consume event"\nmaturity="outline"\n',
    )
    assert state(repo)["areas"] == ["notify", "refund"]
    scoped = 'scope="deduplicate"\ncontract="receive request"\nacceptance="one receipt"\nfailure="no duplicate"\n'
    pass_stage(repo, 4, 'area="refund"\n' + scoped, "refund")
    assert state(repo, "--area", "refund")["stage"] == "S5"
    assert state(repo, "--area", "notify")["status"] == "needs-material"
    send(repo, 4, 'area="notify"\n' + scoped, "notify")
    assert "阻断" in state(repo, "--area", "notify")["next"]
    assert state(repo, "--area", "refund")["status"] == "ready"
    brief = run(repo, "brief", "--inspect")
    assert "S4 choose-area" in brief.stdout
    assert run(repo, "design", "advance", "notify").returncode
    # Both independent reviews exist at this commit. An owner decision can select
    # exactly one of them; copying that same signed-off document to its sibling fails.
    fix = '[[resolutions]]\nquestion="Retention?"\ndecision="Retain 30 days"\n'
    notify, rev = send(repo, 4, 'area="notify"\n' + scoped + fix, "notify")
    both = review(repo, notify, rev, state(repo, "--area", "notify")["fingerprint"])
    refund = f"{BASE}/areas/refund/s4"
    decision(repo, refund, both, "approve-next")
    put(repo, notify + "-decision.toml", (repo / (refund + "-decision.toml")).read_text())
    commit(repo, "docs: copy a different area's decision")
    assert state(repo, "--area", "refund")["status"] == "ready"
    assert "独审指纹" in state(repo, "--area", "notify")["next"]
    decision(repo, notify, both, "approve-next")
    (repo / "unrelated.tmp").write_text("local scratch")
    accepted = state(repo, "--area", "notify")
    assert accepted["status"] == "ready" and not accepted["working_records_changed"]
    pending = repo / (notify + "-decision.toml")
    pending.write_text(pending.read_text().replace("approve-next", "defer"))
    fixed = state(repo, "--area", "notify")
    assert fixed["status"] == "ready" and fixed["working_records_changed"] and "未提交" in fixed["basis_note"]


def test_new_dispatch_cannot_bypass_enabled_gate_with_old_fixed_base(tmp_path):
    from design_pilot import CORE, Pilot

    pilot = Pilot(tmp_path / "old", "new", [sys.executable, "-m", "devkit"])
    pilot.setup()
    pilot.draft()
    pilot.synthetic_review()
    pilot.approve("synthetic previous scope")
    base = git(pilot.root, "rev-parse", "HEAD")
    index = pilot.root / "docs/INDEX.md"
    index.write_text(index.read_text() + f"\n| {BASE}/ | 阶段固定记录 | 审核时 | 有效 | 2026-11-30 |\n")
    send(pilot.root, 0, start(pilot.root))
    refused = pilot.run("spawn", CORE, "--base", base, "--root", pilot.root, expected=1)
    assert "S0 needs-review" in refused.stderr
    assert not pilot.worktree(CORE).exists()
    stale = tmp_path / "old-checkout"
    git(pilot.root, "worktree", "add", "--detach", str(stale), base)
    for use_main in (True, False):
        if not use_main:
            git(pilot.root, "branch", "-m", "main", "trunk")
        refused = pilot.run("spawn", CORE, "--base", base, "--root", stale, expected=1)
        assert "S0 needs-review" in refused.stderr
        assert not git(pilot.root, "branch", "--list", "feat/domains-receipts")
    # The actual default is trunk; main can be a historical branch with no gate.
    git(pilot.root, "branch", "main", base)
    git(pilot.root, "update-ref", "refs/remotes/origin/trunk", git(pilot.root, "rev-parse", "trunk"))
    git(pilot.root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
    for remove_local in (False, True):
        if remove_local:
            git(pilot.root, "switch", "--detach", base)
            git(pilot.root, "branch", "-D", "trunk")
        refused = pilot.run("spawn", CORE, "--base", base, "--root", stale, expected=1)
        assert "S0 needs-review" in refused.stderr
    assert git(stale, "rev-parse", "HEAD") == base


def test_existing_fixed_ticket_continues_after_new_project_gate(tmp_path):
    from design_pilot import PORT
    from test_r2_tickets import prepare

    pilot = prepare(tmp_path)
    root = pilot.root
    pilot.approve("synthetic existing dispatch")
    base = git(root, "rev-parse", "HEAD")
    pilot.run("spawn", PORT, "--root", root, "--ticket", "T2")
    index = root / "docs/INDEX.md"
    index.write_text(index.read_text() + f"\n| {BASE}/ | 阶段固定记录 | 审核时 | 有效 | 2026-11-30 |\n")
    send(root, 0, start(root))
    pilot.run("spawn", PORT, "--root", root, "--ticket", "T2", "--reuse", "--base", base)
    assert git(pilot.worktree(PORT), "rev-parse", "HEAD") == base
