"""Two successive source changes against the same global decision and public evidence."""

from brownfield_fixture import commit, git, put
from design_pilot import CORE, PORT, REVIEW
from test_r2_iteration import CHANGE, SPEC, add_private, sample, scope_review


def test_two_reviewed_private_revisions_and_idle_dispatch(tmp_path):
    import json

    from devkit.runtime import brownfield_gate, design_gate

    p = sample(tmp_path)
    root = p.root
    helper = "rates/internal.py"
    named = "journey/test_parcel.py::test_receipt"
    texts = (
        "def normalize(amount):\n    return int(amount)\n",
        "def normalize(amount):\n    normalized = int(amount)\n    return normalized\n",
        'def normalize(amount):\n    """Convert the incoming amount to an integer."""\n    return int(amount)\n',
    )
    layout = root / "docs/architecture/layout.toml"
    layout.write_text(layout.read_text() + f'private_sources = ["{helper}"]\n')
    put(root, helper, texts[0])
    price = root / "rates/price.py"
    price.write_text(
        "from .internal import normalize\n" + price.read_text().replace("weight * 3", "normalize(weight * 3)")
    )
    commit(root, "feat: declare normalization seam")
    p.synthetic_review()
    p.approve("fixture: independent shared design review")
    approval = design_gate.storage(root).read_bytes()
    public_fp = p.inspect()["fingerprint"]
    git(root, "branch", "integ/shells-clients", "HEAD")
    public_paths = [
        "rates/price.py",
        "parcel.py",
        "labels/receipt.py",
        "contracts/receipts-submit.md",
        named.split("::")[0],
    ]
    public = [git(root, "rev-parse", "HEAD:" + path) for path in public_paths]
    for index in (1, 2):
        folder = f"{CHANGE}-{index}"
        old = git(root, "rev-parse", f"HEAD:{helper}")
        scratch = tmp_path / "reviewed.py"
        scratch.write_text(texts[index])
        new = git(root, "hash-object", str(scratch))
        put(root, folder + "/proposal.md", "# 私有金额换算\n- 状态：已确认\n- 确认：合成区域负责人\n")
        put(root, folder + "/delta.md", "# 等价调整\n输入仍经 int(amount) 计算，公共计费结果与拒绝规则保持原义。\n")
        put(root, folder + "/tasks.md", f"# 具名验证\n复核 {named}，前版 {old}。\n- 已核私有成果：{helper} {new}\n")
        source = commit(root, "docs: fix scope, original code and intended outcome")
        with (root / REVIEW).open("a") as out:
            out.write(
                f'\n[[implementation_review]]\nnode="{CORE}"\npath="{helper}"\nbefore="{old}"\nafter="{new}"\ncases=["{named}"]\n'
            )
        base = scope_review(root, folder)
        p.run("design", "verify", "--root", root)
        if index == 2:
            p.run("design", "advance", CORE, "--root", root)
        p.run("spawn", CORE, "--root", root)
        tree = p.worktree(CORE)
        put(tree, helper, texts[index])
        spec = tree / SPEC
        body = spec.read_text()
        if "## 已验局部增量" not in body:
            body += "\n## 已验局部增量\n"
        spec.write_text(body + f"- {base}:{folder}/delta.md\n")
        tip = commit(tree, "refactor: preserve normalization behavior")
        assert git(tree, "rev-parse", f"{source}:{helper}") == old
        assert git(tree, "rev-parse", f"{tip}:{helper}") == new
        diff = git(tree, "diff", base, tip, "--", helper)
        dest = tmp_path / f"candidate-{index}"
        p.run("brownfield", "candidate", dest, "--root", root, "--base", base, "--select", f"{CORE}={tip}")
        candidate = git(dest, "rev-parse", "HEAD")
        receipt = json.loads((brownfield_gate.store(root) / "candidates" / f"{candidate}.json").read_text())
        local = receipt["regional_reviews"][CORE]
        assert local["review"] == git(root, "rev-parse", f"{base}:{REVIEW}")
        assert local["implementations"][helper] == {"before": old, "after": new, "cases": [named]}
        assert any(
            test.get("nodeid") == named and test["counts"]["passed_cases"] == [named]
            for test in receipt["regional_tests"]
        )
        p.run("brownfield", "promote", candidate, "--yes", "--root", root)
        p.run("design", "verify", "--root", root)
        p.run("design", "advance", CORE, "--root", root)
        p.run("git", "tidy", "--root", root)
        assert git(root, "rev-parse", f"HEAD:{helper}") == new
        assert p.inspect()["fingerprint"] == public_fp and design_gate.storage(root).read_bytes() == approval
        assert [git(root, "rev-parse", "HEAD:" + path) for path in public_paths] == public
        print(
            f"round={index} scope={source}:{folder} before={old} after={new} named={named} promoted={candidate}\n{diff}"
        )
    p.run("design", "advance", PORT, "--root", root)
    p.run("spawn", PORT, "--root", root)
    assert git(p.worktree(PORT), "rev-parse", f"HEAD:{helper}") == new
    print(f"idle {PORT} spawned at {git(p.worktree(PORT), 'rev-parse', 'HEAD')}")


def test_existing_local_appendix_recovers_without_global_reapproval(tmp_path):
    from devkit.runtime import design_gate

    p = sample(tmp_path)
    r = p.root
    approval = design_gate.storage(r).read_bytes()
    folder = CHANGE + "-archived"
    for name in ("proposal", "delta", "tasks"):
        put(r, f"{folder}/{name}.md", (r / f"{CHANGE}/{name}.md").read_text())
    old = commit(r, "docs: existing region-local text from before scoped review")
    git(r, "branch", "integ/shells-clients", old)
    add_private(p, old, folder)
    bad = p.run("design", "verify", "--root", r, expected=1)
    assert "公共边界独审" in bad.stderr
    base = scope_review(r, folder)
    p.run("design", "verify", "--root", r)
    dest = tmp_path / "rechecked"
    p.run("brownfield", "candidate", dest, "--root", r, "--base", base, "--select", f"{CORE}={base}")
    sha = git(dest, "rev-parse", "HEAD")
    p.run("brownfield", "promote", sha, "--root", r, "--yes")
    p.run("design", "advance", PORT, "--root", r)
    p.run("spawn", PORT, "--root", r)
    assert git(p.worktree(PORT), "rev-parse", "HEAD") == base
    assert design_gate.storage(r).read_bytes() == approval
    print(f"old local appendix refused; reviewed on main at {base}; renewed receipt {sha}; idle region dispatched")
