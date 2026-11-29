"""Actual CLI on isolated Git repositories. Decisions here are synthetic, not project approvals."""

import sys

import pytest
from brownfield_fixture import commit, git, put
from design_pilot import CORE, PORT, REVIEW, Pilot

SPEC = f"modules/{CORE}/spec/SPEC.md"
CHANGE = f"modules/{CORE}/changes/fix-label"


def scope_review(root, folder=CHANGE):
    source = git(root, "rev-parse", "HEAD")
    review = root / REVIEW
    with review.open("a") as out:
        out.write(f'\n[[local_spec_review]]\nnode="{CORE}"\nfolder="{folder}"\nsource="{source}"\n')
    return commit(root, "docs: independently classify exact regional increment")


def sample(tmp_path, *, local=True, command=None):
    p = Pilot(tmp_path / "pilot", "existing", command or [sys.executable, "-B", "-m", "devkit"])
    p.setup()
    p.draft()
    root = p.root
    layout = root / "docs/architecture/layout.toml"
    # A finished application; the old approved journey already tests status and non-overwrite.
    t = layout.read_text().replace(
        '["rates/record.py", "labels/client.py", "labels/tests"]', '["rates/price.py", "labels/receipt.py"]'
    )
    import json

    from devkit.runtime.brownfield_gate import store

    origin = json.loads((store(root) / "source.json").read_text())["revision"]
    t += f'source_revision = "{origin}"\n'
    if local:
        t += f'\n[local_specs."{CORE}"]\nchecks = ["journey/test_parcel.py"]\n'
        t += 'public_sources = ["rates/price.py", "parcel.py", "labels/receipt.py"]\n'
    layout.write_text(t)
    put(root, CHANGE + "/proposal.md", "# 细化内部名称\n- 状态：已确认\n- 确认：样本区域负责人 F\n")
    put(root, CHANGE + "/delta.md", "# 内部命名\n本区打印内部标签时统一使用 fee_text，外部收据不变。\n")
    put(root, CHANGE + "/tasks.md", "# 完成证据\n运行 journey/test_parcel.py。\n")
    commit(root, "docs: approve isolated fixture boundaries")
    p.synthetic_review()
    if local:
        scope_review(root)
    p.approve("controlled fixture decision R2")
    return p


def add_private(p, revision, name=CHANGE):
    spec = p.root / SPEC
    with spec.open("a") as f:
        if "## 已验局部增量" not in spec.read_text():
            f.write("\n## 已验局部增量\n")
        f.write(f"- {revision}:{name}/delta.md\n")
    return commit(p.root, "docs: incorporate confirmed local increment")


def test_private_iteration_and_fresh_clone(tmp_path):
    p = sample(tmp_path)
    r = p.root
    approved = git(r, "rev-parse", "HEAD")
    old = p.inspect()["fingerprint"]
    add_private(p, approved)
    p.run("spawn", PORT, "--force", "--root", r, expected=1)
    p.run("design", "verify", "--root", r)
    assert p.inspect()["fingerprint"] == old
    p.run("spawn", PORT, "--root", r)
    for part in ("proposal", "tasks", "delta"):
        put(r, CHANGE + "-2/" + part + ".md", (r / (CHANGE + "/" + part + ".md")).read_text() + "\n第二次。\n")
    point = commit(r, "docs: confirm second local increment")
    scope_review(r, CHANGE + "-2")
    add_private(p, point, CHANGE + "-2")
    p.run("design", "verify", "--root", r)
    assert p.inspect()["fingerprint"] == old
    clone = tmp_path / "cold"
    git(r, "clone", "-q", "--no-local", str(r), str(clone))
    p.run("design", "verify", "--root", clone, expected=1)
    # Operator uses original decision at its reachable SHA, not a copied receipt.
    git(clone, "switch", "--detach", approved)
    p.run("design", "approve", "--root", clone, "--decision", "controlled fixture decision R2")
    git(clone, "switch", "main")
    p.run("design", "verify", "--root", clone)


@pytest.mark.parametrize("lag", [False, True])
def test_idle_unselected_and_unmerged_branches(tmp_path, lag):
    p = sample(tmp_path)
    r = p.root
    base = git(r, "rev-parse", "HEAD")
    branch = "integ/shells-clients"
    git(r, "branch", branch, base)
    p.run("spawn", CORE, "--root", r)
    w = p.worktree(CORE)
    s = w / f"modules/{CORE}/memory/STATE.md"
    s.write_text(s.read_text() + "\n内部记录。\n")
    tip = commit(w, "docs: record local work")
    candidate = tmp_path / "candidate"
    p.run("brownfield", "candidate", candidate, "--root", r, "--base", base, "--select", f"{CORE}={tip}")
    sha = git(candidate, "rev-parse", "HEAD")
    p.run("brownfield", "promote", sha, "--yes", "--root", r)
    if lag:
        put(r, "unrelated.txt", "Unrelated maintenance.\n")
        commit(r, "docs: unrelated maintenance")
    p.run("design", "verify", "--root", r)
    parked = tmp_path / "parked"
    git(r, "worktree", "add", str(parked), branch)
    p.run("design", "advance", PORT, "--root", r, expected=1)
    git(r, "worktree", "remove", str(parked))
    p.run("design", "advance", PORT, "--root", r)
    assert git(r, "rev-parse", branch) == git(r, "rev-parse", "HEAD")
    p.run("spawn", PORT, "--root", r)
    git(r, "worktree", "add", str(parked), branch)
    put(parked, "local-only.txt", "preserve")
    own = commit(parked, "docs: preserve unmerged work")
    git(r, "worktree", "remove", str(parked))
    p.run("design", "advance", PORT, "--root", r, expected=1)
    assert git(r, "rev-parse", branch) == own


def test_actual_behavior_change_with_identical_public_docs_and_tests(tmp_path):
    p = sample(tmp_path)
    r = p.root
    auth = git(r, "rev-parse", "HEAD")
    code = r / "rates/price.py"
    code.write_text(code.read_text().replace('ValueError("weight")', 'ValueError("incorrect weight")'))
    commit(r, "feat: alter public rejection meaning")
    # Actual authority exposes a different failure. Existing legacy journey only checks exit code.
    import subprocess

    actual = subprocess.run(
        [sys.executable, "-c", "from rates.price import price; price(-1)"], cwd=r, capture_output=True, text=True
    )
    assert "ValueError: incorrect weight" in actual.stderr
    assert git(r, "diff", "--name-only", auth) == "rates/price.py"
    p.run("design", "verify", "--root", r, expected=1)
    p.run("spawn", PORT, "--root", r, "--force", expected=1)


@pytest.mark.parametrize("case", ["test_receipt", "test_missing_named_boundary"])
def test_area_candidate_replays_private_implementation_and_preserves_unknown_sources(tmp_path, case):
    p = sample(tmp_path)
    root = p.root
    layout = root / "docs/architecture/layout.toml"
    layout.write_text(layout.read_text() + 'private_sources = ["rates/internal.py"]\n')
    put(root, "rates/internal.py", "def normalize(amount):\n    return int(amount)\n")
    put(
        root,
        "rates/price.py",
        (root / "rates/price.py")
        .read_text()
        .replace("return weight * 3", "from .internal import normalize\n    return normalize(weight * 3)"),
    )
    put(root, "rates/unknown.py", "SIGNAL = 1\n")
    import hashlib

    update = "def normalize(amount):\n    return amount if type(amount) is int else int(amount)\n"
    raw = update.encode()
    planned = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    task = root / CHANGE / "tasks.md"
    task.write_text(task.read_text() + f"\n- 已核私有成果：rates/internal.py {planned}\n")
    commit(root, "docs: bind local implementation seam and behavior")
    p.synthetic_review()
    # Regional confirmation alone is NOT enough. Independent joint review binds exact
    # source bytes and a specific public boundary case, using the existing review file.
    review = root / "docs/architecture/design-review.toml"
    review.write_text(
        review.read_text() + f'\n[[implementation_review]]\nnode="{CORE}"\n'
        f'path="rates/internal.py"\nbefore="{git(root, "rev-parse", "HEAD:rates/internal.py")}"\nafter="{planned}"\n'
        f'cases=["journey/test_parcel.py::{case}"]\n'
    )
    commit(root, "docs: independently review normalization and name public boundary test")
    scope_review(root)
    p.approve("fixture: internal normalization only")
    base = git(root, "rev-parse", "HEAD")
    p.run("spawn", CORE, "--root", root)
    w = p.worktree(CORE)
    put(w, "rates/internal.py", "def normalize(amount):\n    return amount if type(amount) is int else int(amount)\n")
    spec = w / SPEC
    spec.write_text(spec.read_text() + f"\n## 已验局部增量\n- {base}:{CHANGE}/delta.md\n")
    tip = commit(w, "refactor: normalize private amount without public changes")
    dest = tmp_path / "private"
    if case != "test_receipt":
        bad = p.run(
            "brownfield", "candidate", dest, "--root", root, "--base", base, "--select", f"{CORE}={tip}", expected=1
        )
        assert "未实际通过" in bad.stderr
        assert git(root, "rev-parse", "HEAD") == base
        return
    p.run("brownfield", "candidate", dest, "--root", root, "--base", base, "--select", f"{CORE}={tip}")
    sha = git(dest, "rev-parse", "HEAD")
    p.run("brownfield", "promote", sha, "--yes", "--root", root)
    p.run("design", "verify", "--root", root)
    put(root, "rates/unknown.py", "SIGNAL = 2\n")
    commit(root, "feat: change unclassified area source")
    p.run("design", "verify", "--root", root, expected=1)


def test_unconfirmed_private_source_cannot_change_public_semantics(tmp_path):
    p = sample(tmp_path)
    r = p.root
    layout = r / "docs/architecture/layout.toml"
    layout.write_text(layout.read_text() + 'private_sources = ["rates/internal.py"]\n')
    put(r, "rates/internal.py", 'error = "weight"\n')
    put(
        r,
        "rates/price.py",
        "from .internal import error\n"
        + (r / "rates/price.py").read_text().replace('ValueError("weight")', "ValueError(error)"),
    )
    commit(r, "docs: approve original private seam")
    p.synthetic_review()
    p.approve("fixture: public failure semantics are unchanged")
    put(r, "rates/internal.py", 'error = "incorrect weight"\n')
    commit(r, "feat: change public error through private source")
    bad = p.run("design", "verify", "--root", r, expected=1)
    assert "成果" in bad.stderr
