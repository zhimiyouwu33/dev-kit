import json
import sys

from brownfield_fixture import commit, git, put
from design_pilot import ARCH, CORE, Pilot

from devkit.runtime import brownfield_gate, design_gate

CASE = "docs/requirements/changes/add-history"


def test_fixed_requirements_precede_every_design_decision(tmp_path):
    pilot = Pilot(tmp_path / "history", "existing", [sys.executable, "-m", "devkit"])
    pilot.setup()
    pilot.draft()
    root = pilot.root
    layout = root / (ARCH + "layout.toml")
    original = layout.read_text()
    layout.write_text(f'recovery_change = "{CASE}"\n' + original)
    names = [f"{CASE}/{name}.md" for name in ("delta", "coverage", "acceptance")]
    for name in names:
        put(root, name, "Historical sample includes both timeout and retry.\n")
    index = root / "docs/INDEX.md"
    index.write_text(index.read_text() + f"\n| {CASE}/ | 历史来源及确认 | 恢复时 | 有效 | 2026-11-27 |\n")
    source = commit(root, "docs: freeze requirements and source coverage")
    baseline = brownfield_gate.store(root) / "approval.json"
    pilot.run("design", "approve", "--root", root, "--decision", "design only", expected=1)
    assert not baseline.exists()
    review = f"{CASE}/review.md"
    inputs = "\n".join(f'{json.dumps(n)} = "{git(root, "rev-parse", source + ":" + n)}"' for n in names)
    put(
        root,
        review,
        f"""```devkit-requirements-review
revision = "{source}"
author = "fixture-author"
reviewer = "fixture-reviewer"
status = "pass"
coverage = "All three fixture inputs checked including retry."
[inputs]
{inputs}
```
""",
    )
    reviewed = commit(root, "docs: fix independent review fixture")
    put(
        root,
        f"{CASE}/proposal.md",
        f"""- 状态：已确认

```devkit-requirements-decision
owner = "fixture-owner"
status = "deferred"
decision = "Accept these requirements including retry."
review_revision = "{reviewed}"
```
""",
    )
    commit(root, "docs: fix separate owner decision fixture")
    pilot.run("design", "approve", "--root", root, "--decision", "design only", expected=1)
    proposal = root / CASE / "proposal.md"
    proposal.write_text(proposal.read_text().replace('status = "deferred"', 'status = "approved"'))
    commit(root, "docs: record positive requirement decision")
    assert set(names) <= pilot.inspect()["inputs"].keys()
    pilot.synthetic_review()
    pilot.approve("fixture design approval")
    good = git(root, "rev-parse", "HEAD")
    prior = baseline.read_bytes()
    put(root, names[0], "timeout only\n")
    commit(root, "docs: introduce unreviewed requirements change")
    pilot.run("design", "approve", "--root", root, "--decision", "design alone", expected=1)
    pilot.run("design", "verify", "--root", root, expected=1)
    assert baseline.read_bytes() == prior
    # Removing the pointer cannot make a fresh clone into an ungoverned project.
    layout.write_text(original.replace('route = "existing"', 'route = "new"'))
    commit(root, "docs: drop recovery reference and change route")
    clone = tmp_path / "reader"
    git(root, "clone", "-q", str(root), str(clone))
    assert "重大恢复" in pilot.run("design", "inspect", "--root", clone, expected=1).stderr
    shallow = tmp_path / "shallow"
    git(root, "clone", "--depth=1", "-q", root.as_uri(), str(shallow))
    assert "浅克隆" in pilot.run("design", "inspect", "--root", shallow, expected=1).stderr
    assert design_gate.require_ready(root, good)["recovery_change"] == CASE
    git(root, "config", "core.hooksPath", "/dev/null")  # Model an externally created incomplete revision.
    layout.unlink()
    commit(root, "docs: remove layout entirely")
    assert design_gate.applies(root, "HEAD")
    assert not (root.parent / "project-wt" / CORE.replace("/", "-")).exists()
