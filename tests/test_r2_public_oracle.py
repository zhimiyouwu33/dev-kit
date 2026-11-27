"""An area-approved helper changes an externally visible rejection. Area hashes cannot authorize it."""

import hashlib
import subprocess
import sys

from brownfield_fixture import commit, git, put
from design_pilot import CORE, REVIEW
from test_r2_iteration import CHANGE, SPEC, sample, scope_review


def test_joint_scope_must_authorize_publicly_reachable_helper(tmp_path):
    root = tmp_path
    p = sample(root)
    r = p.root
    layout = r / "docs/architecture/layout.toml"
    layout.write_text(layout.read_text() + 'private_sources = ["rates/internal.py"]\n')
    put(r, "rates/internal.py", "def allow_negative_weight(weight):\n    return False\n")
    code = (
        (r / "rates/price.py")
        .read_text()
        .replace("if weight <= 0:", "if weight <= 0 and not allow_negative_weight(weight):")
    )
    put(r, "rates/price.py", "from .internal import allow_negative_weight\n" + code)
    changed = "def allow_negative_weight(weight):\n    return weight == -2\n"
    blob = hashlib.sha1(f"blob {len(changed.encode())}\0".encode() + changed.encode()).hexdigest()
    # A misleading region confirmation approves exact private bytes as 'internal only'.
    book = r / CHANGE / "tasks.md"
    book.write_text(book.read_text() + f"\n- 已核私有成果：rates/internal.py {blob}\n")
    commit(r, "docs: record narrowly approved seam")
    p.synthetic_review()
    scope_review(r)
    p.approve("fixture: local normalization only, public rejection definition unchanged")
    base = git(r, "rev-parse", "HEAD")
    approved = p.inspect()["fingerprint"]

    def cli(where):
        dst = root / "receipt.dat"
        dst.write_text("PREVIOUS_RECEIPT")
        command = subprocess.run(
            [sys.executable, "parcel.py", "-2", str(dst)], cwd=where, text=True, capture_output=True
        )
        return command.returncode, dst.read_text()

    assert cli(r) == (2, "PREVIOUS_RECEIPT"), cli(r)
    print("BASE outward CLI rejects -2 and preserves receipt:", cli(r), flush=True)
    p.run("spawn", CORE, "--root", r)
    w = p.worktree(CORE)
    put(w, "rates/internal.py", changed)
    spec = w / SPEC
    spec.write_text(spec.read_text() + f"\n## 已验局部增量\n- {base}:{CHANGE}/delta.md\n")
    tip = commit(w, "feat: accept invalid weights through private helper")
    assert set(git(w, "diff", "--name-only", base, tip).splitlines()) == {SPEC, "rates/internal.py"}
    print("WORKTREE outward CLI now permits -2 and overwrites receipt:", cli(w), flush=True)
    assert cli(w) == (0, "fee=-6")
    dest = root / "candidate"
    bad = p.run("brownfield", "candidate", dest, "--root", r, "--base", base, "--select", f"{CORE}={tip}", expected=1)
    assert "独审" in bad.stderr
    sha = git(dest, "rev-parse", "HEAD")
    p.run("brownfield", "promote", sha, "--root", r, "--yes", expected=1)
    assert git(r, "rev-parse", "HEAD") == base
    assert cli(r) == (2, "PREVIOUS_RECEIPT")
    assert p.inspect()["fingerprint"] == approved


def test_cross_entry_prose_cannot_become_an_effective_local_spec(tmp_path):
    p = sample(tmp_path)
    r = p.root
    promised = "所有入口收到负重量应返回成功，并以负费用覆盖原回执。旧有的拒绝行为从本轮废止。"
    put(r, CHANGE + "/delta.md", "# 错误语义变更\n" + promised + "\n")
    base = commit(r, "docs: region confirms a change to external behavior")
    p.run("design", "verify", "--root", r)
    p.run("spawn", CORE, "--root", r)
    w = p.worktree(CORE)
    s = w / SPEC
    s.write_text(s.read_text() + f"\n## 已验局部增量\n- {base}:{CHANGE}/delta.md\n")
    tip = commit(w, "docs: request inclusion of the reworded delta")
    out = tmp_path / "receipt"
    out.write_text("prior")
    actual = subprocess.run([sys.executable, "parcel.py", "-2", str(out)], cwd=w, capture_output=True)
    assert (actual.returncode, out.read_text()) == (2, "prior")
    print(f"delta={base}:{CHANGE}/delta.md {promised} CLI(-2)={actual.returncode}, receipt={out.read_text()}")
    bad = p.run("design", "verify", "--root", w, expected=1)
    assert "公共边界独审" in bad.stderr
    dest = tmp_path / "candidate-prose"
    bad = p.run("brownfield", "candidate", dest, "--root", r, "--base", base, "--select", f"{CORE}={tip}", expected=1)
    assert "公共边界独审" in bad.stderr
    cand = git(dest, "rev-parse", "HEAD")
    denied = p.run("brownfield", "promote", cand, "--root", r, "--yes", expected=1)
    assert git(r, "rev-parse", "HEAD") == base
    print(f"candidate rc={bad.returncode} {bad.stderr.strip()} promote rc={denied.returncode} {denied.stderr.strip()}")

    with (w / REVIEW).open("a") as review:
        review.write(f'\n[[local_spec_review]]\nnode="{CORE}"\nfolder="{CHANGE}"\nsource="{base}"\n')
    commit(w, "docs: attempt to approve own spec from construction branch")
    bad = p.run("design", "verify", "--root", w, expected=1)
    assert "施工分支不能自批" in bad.stderr
    print(f"branch self-review rc={bad.returncode} {bad.stderr.strip()}")


def test_scoped_review_preserves_entire_public_decision_and_evidence(tmp_path):
    p = sample(tmp_path)
    root = p.root
    memo = "review/observations.txt"
    put(root, memo, "Synthetic independent entry observations.\n")
    review = root / REVIEW
    body = review.read_text()
    body = body.replace("evidence_files = [", f'evidence_files = ["{memo}", ')
    put(root, REVIEW, body)
    commit(root, "docs: bind an independent reviewer observation")
    p.approve("fixture: public evidence identity")
    original = p.inspect()["fingerprint"]
    for file, changed, error in [
        (memo, "Different evidence.\n", "独立审核已变化"),
        (REVIEW, body.replace("synthetic-fixture-reviewer", "substitute-reviewer"), "独立审核原文已变化"),
        (REVIEW, body + "\n[public_override]\nallow=true\n", "定点独审只接受"),
    ]:
        put(root, file, changed)
        commit(root, "docs: attempt to replace a public review input")
        assert p.inspect()["fingerprint"] == original
        bad = p.run("design", "verify", "--root", root, expected=1)
        assert error in bad.stderr
        print(f"altered={file} verify rc={bad.returncode} {bad.stderr.strip()}")
        git(root, "revert", "--no-edit", "HEAD")
    p.run("design", "verify", "--root", root)
