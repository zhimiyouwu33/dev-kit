"""Unresolved delivery dependencies do not become runnable just because a box is checked."""

import pytest
from brownfield_fixture import commit, git, put
from design_pilot import CORE, PORT
from test_r2_iteration import CHANGE, sample

BOOK = CHANGE + "/tasks.md"


def confirm_book(r):
    from pathlib import Path

    def oid(p):
        return git(r, "hash-object", str(Path(r) / p))

    put(
        r,
        CHANGE + "/proposal.md",
        f"# 确认本次共同变更\n- 状态：已确认\n- 确认：受控夹具负责人\n"
        f"- 已核规格：{oid(CHANGE + '/delta.md')}\n- 已核票据：{oid(BOOK)}\n",
    )


def book(r, blob, *, cycle=False):
    text = f'''# 共同交付：运费收据
```devkit-tickets
parent = "P1"
journey = "journey/test_parcel.py"
[[tickets]]
id = "T1"
node = "{CORE}"
state = "done"
result = "rates/price.py"
blob = "{blob}"
needs = {["T2:result"] if cycle else []}
[[tickets]]
id = "T2"
node = "{PORT}"
state = "ready"
result = "labels/receipt.py"
blob = "{git(r, "rev-parse", "HEAD:labels/receipt.py")}"
needs = ["T1:result"]
```
'''
    put(r, BOOK, text)
    confirm_book(r)


def prepare(tmp_path, *, wrong=False, cycle=False, command=None):
    p = sample(tmp_path, command=command)
    r = p.root
    book(r, "0" * 40 if wrong else git(r, "rev-parse", "HEAD:rates/price.py"), cycle=cycle)
    path = r / "docs/architecture/layout.toml"
    path.write_text(f'ticket_books = ["{BOOK}"]\n' + path.read_text())
    commit(r, "docs: bind authoritative task list")
    p.synthetic_review()
    return p


@pytest.mark.parametrize("reuse", [False, True])
def test_missing_result_blocks_first_and_reused_area(tmp_path, reuse):
    p = prepare(tmp_path, wrong=True)
    r = p.root
    p.approve("fixture decision")
    p.run("spawn", PORT, "--root", r, "--ticket", "T2", expected=1)
    assert not p.worktree(PORT).exists()
    if reuse:
        name = "feat/" + PORT.replace("/", "-")
        dest = p.worktree(PORT)
        git(r, "worktree", "add", "-b", name, str(dest), "HEAD")
        refused = p.run("spawn", PORT, "--root", r, "--ticket", "T2", "--reuse", expected=1)
        assert "成果" in refused.stderr
        assert git(dest, "status", "--porcelain") == ""


def test_complete_graph_and_partial_candidate(tmp_path):
    p = prepare(tmp_path)
    r = p.root
    p.approve("fixture decision")
    p.run("spawn", PORT, "--root", r, expected=1)
    p.run("spawn", PORT, "--root", r, "--ticket", "T2")
    p.run("spawn", PORT, "--root", r, "--ticket", "T2", "--reuse")
    base = git(r, "rev-parse", "HEAD")
    args = ("--root", r, "--base", base, "--close", "P1", "--select", f"{PORT}={base}")
    refused = p.run("brownfield", "candidate", tmp_path / "partial", *args, expected=1)
    assert "T1" in refused.stderr
    p.run("brownfield", "candidate", tmp_path / "joint", *args, "--select", f"{CORE}={base}")


def test_cycle_is_not_dispatchable(tmp_path):
    p = prepare(tmp_path, cycle=True)
    p.approve("fixture decision")
    bad = p.run("spawn", PORT, "--root", p.root, "--ticket", "T2", expected=1)
    assert "循环" in bad.stderr


def test_new_unmapped_cannot_close_cross_area_by_direct_integrate(repo):
    from dispatch_fixture import approve_dispatch
    from test_spawn import prepare as seed

    from devkit.cli import main
    from devkit.runtime import design_gate

    seed(repo)
    approve_dispatch(repo)
    layout = repo / design_gate.LAYOUT
    taskbook = "modules/kernel/changes/fix-label/tasks.md"

    def node_spec(node):
        return f"modules/{node}/spec/SPEC.md"

    a, b = "kernel", "domains/billing"
    text = '# One authority\n```devkit-tickets\nparent="P"\njourney="tests/test_dispatch_baseline.py"\n'
    for i, n in enumerate((a, b)):
        path = node_spec(n)
        text += f'[[tickets]]\nid="T{i}"\nnode="{n}"\nstate="ready"\nneeds=[]\n'
        text += f'result="{path}"\nblob="{git(repo, "rev-parse", "HEAD:" + path)}"\n'
    put(repo, taskbook, text + "```\n")
    layout.write_text(f'ticket_books=["{taskbook}"]\n' + layout.read_text())
    rev = commit(repo, "docs: assign parent integration")
    review = repo / design_gate.REVIEW
    import re

    review.write_text(
        re.sub(
            r'fingerprint = "[a-f0-9]+"', f'fingerprint = "{design_gate.snapshot(repo, rev)[2]}"', review.read_text()
        )
    )
    rev = commit(repo, "docs: approve synthetic joint case")
    assert main(["design", "approve", "--root", str(repo), "--decision", "fixture"]) == 0
    git(repo, "branch", "integ/kernel", rev)
    git(repo, "branch", "feat/kernel", rev)
    assert main(["git", "integrate", "kernel", "--root", str(repo), "--to-main"]) == 1
    assert git(repo, "rev-parse", "main") == rev


def test_directory_policy_and_contract_only_is_not_implementation(tmp_path):
    p = sample(tmp_path)
    r = p.root
    book(r, git(r, "rev-parse", "HEAD:contracts/receipts-submit.md"))
    tasks = r / BOOK
    tasks.write_text(
        tasks.read_text()
        .replace('result = "rates/price.py"', 'result = "contracts/receipts-submit.md"')
        .replace('"done"', '"ready"')
        .replace("T1:result", "T1:contract")
    )
    layout = r / "docs/architecture/layout.toml"
    layout.write_text(f'ticket_books = ["modules/{CORE}/changes"]\n' + layout.read_text())
    confirm_book(r)
    commit(r, "docs: approved contract seam without implementation")
    p.synthetic_review()
    p.approve("contract only")
    p.run("spawn", PORT, "--root", r, "--ticket", "T2")
    tasks.write_text(tasks.read_text().replace("T1:contract", "T1:result"))
    confirm_book(r)
    commit(r, "docs: require delivered implementation instead")
    p.run("design", "verify", "--root", r)
    wt = p.worktree(PORT)
    fresh = git(r, "rev-parse", "HEAD")
    git(wt, "merge", "--ff-only", fresh)
    refused = p.run("spawn", PORT, "--root", r, "--ticket", "T2", "--reuse", "--base", fresh, expected=1)
    assert "实现前置" in refused.stderr


@pytest.mark.parametrize("action", ["first", "reuse", "close"])
def test_draft_tracker_state_is_not_authority(tmp_path, action):
    p = prepare(tmp_path)
    r = p.root
    p.approve("approve tracker mechanism only")
    put(r, CHANGE + "/proposal.md", "# Unconfirmed feature\n- 状态：草稿\n未得到同意。\n")
    base = commit(r, "docs: mark proposal unconfirmed")
    p.run("design", "verify", "--root", r)
    if action == "close":
        bad = p.run(
            "brownfield",
            "candidate",
            tmp_path / "joint",
            "--base",
            base,
            "--select",
            f"{CORE}={base}",
            "--select",
            f"{PORT}={base}",
            "--close",
            "P1",
            "--root",
            r,
            expected=1,
        )
    else:
        extra = []
        if action == "reuse":
            git(r, "worktree", "add", "-b", "feat/" + PORT.replace("/", "-"), str(p.worktree(PORT)), base)
            extra = ["--reuse"]
        bad = p.run("spawn", PORT, "--root", r, "--ticket", "T2", *extra, expected=1)
    assert "提案" in bad.stderr
    assert git(r, "rev-parse", "HEAD") == base
