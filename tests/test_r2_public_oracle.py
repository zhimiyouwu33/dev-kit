"""An area-approved helper changes an externally visible rejection. Area hashes cannot authorize it."""

import hashlib
import subprocess
import sys

from brownfield_fixture import commit, git, put
from design_pilot import CORE
from test_r2_iteration import CHANGE, SPEC, sample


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
