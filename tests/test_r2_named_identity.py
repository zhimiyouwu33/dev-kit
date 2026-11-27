"""Fixed public behavior case cannot be substituted by a same-named smoke method."""

import hashlib

import pytest
from brownfield_fixture import commit, git, put
from design_pilot import CORE
from test_r2_iteration import CHANGE, SPEC, sample, scope_review


@pytest.mark.parametrize("mode", ["duplicate", "valid", "skip", "xfail"])
def test_exact_public_boundary(tmp_path, monkeypatch, mode):
    root = tmp_path
    p = sample(root)
    r = p.root
    layout = r / "docs/architecture/layout.toml"
    layout.write_text(layout.read_text() + 'private_sources = ["rates/internal.py"]\n')
    put(r, "rates/internal.py", "def positive(weight):\n    return weight > 0\n")
    put(
        r,
        "rates/price.py",
        "from .internal import positive\n"
        + (r / "rates/price.py").read_text().replace("weight <= 0", "not positive(weight)"),
    )
    journey = r / "journey/test_parcel.py"
    decorator = {
        "skip": '@pytest.mark.skipif(positive(-2), reason="oracle must not silently skip")\n',
        "xfail": '@pytest.mark.xfail(positive(-2), run=False, reason="oracle must really execute")\n',
    }.get(mode, "")
    journey.write_text(
        journey.read_text()
        + f"""
import pytest
from rates.internal import positive
{decorator}def test_public_denial_and_no_overwrite(tmp_path):
    out = tmp_path / "receipt"
    out.write_text("kept")
    entry = Path(__file__).resolve().parents[1] / "parcel.py"
    assert subprocess.run([sys.executable, entry, "-2", out]).returncode == 2
    assert out.read_text() == "kept"
    """
    )
    journey.write_text(
        journey.read_text()
        + """\nclass TestSmoke:\n    def test_public_denial_and_no_overwrite(self):\n        assert True\n"""
    )
    changed = (
        "def positive(weight):\n    return weight >= 1\n"
        if mode == "valid"
        else "def positive(weight):\n    return weight > 0 or weight == -2\n"
    )
    raw = changed.encode()
    after = hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    t = r / CHANGE / "tasks.md"
    t.write_text(t.read_text() + f"\n- 已核私有成果：rates/internal.py {after}\n")
    commit(r, "docs: fix reviewed boundary fixture")
    p.synthetic_review()
    repo_review = r / "docs/architecture/design-review.toml"
    before = git(r, "rev-parse", "HEAD:rates/internal.py")
    repo_review.write_text(
        repo_review.read_text() + f'\n[[implementation_review]]\nnode="{CORE}"\npath="rates/internal.py"\n'
        f'before="{before}"\nafter="{after}"\n'
        'cases=["journey/test_parcel.py::test_public_denial_and_no_overwrite"]\n'
    )
    commit(r, "docs: designate public denial mandatory for exact local result")
    scope_review(r)
    p.approve("synthetic scope review")
    base = git(r, "rev-parse", "HEAD")
    p.run("spawn", CORE, "--root", r)
    w = p.worktree(CORE)
    put(w, "rates/internal.py", changed)
    s = w / SPEC
    s.write_text(s.read_text() + f"\n## 已验局部增量\n- {base}:{CHANGE}/delta.md\n")
    tip = commit(w, "test: local behavior change")
    if mode == "duplicate":
        monkeypatch.setenv("PYTEST_ADDOPTS", "-k TestSmoke")
    dest = root / "candidate"
    expected = 0 if mode == "valid" else 1
    p.run("brownfield", "candidate", dest, "--root", r, "--base", base, "--select", f"{CORE}={tip}", expected=expected)
    sha = git(dest, "rev-parse", "HEAD")
    p.run("brownfield", "promote", sha, "--root", r, "--yes", expected=expected)
    assert git(r, "rev-parse", "HEAD") == (sha if mode == "valid" else base)
