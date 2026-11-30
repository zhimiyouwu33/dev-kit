import sys

from brownfield_fixture import commit, git, put
from design_pilot import CORE, PORT, Pilot
from test_design_readiness import BASE, decision, pass_stage, review, send, state


def ready_project(tmp_path):
    pilot = Pilot(tmp_path / "ready", "new", [sys.executable, "-m", "devkit"])
    pilot.setup()
    root = pilot.root
    index = root / "docs/INDEX.md"
    diagram = "docs/architecture/domain-map.md"
    index.write_text(
        index.read_text() + f"\n| {BASE}/ | 阶段固定记录 | 审核时 | 有效 | 2026-11-30 |\n"
        f"| {diagram} | 逻辑领域与施工区域 | 设计时 | 有效 | 2026-11-30 |\n"
    )
    material = "Refund and ledger posting are two capabilities behind one receipt entry. Notify separately. "
    material += "All three use the same request ID. Project owner maintains that contract."
    put(root, "source.txt", material)
    put(root, "facts.md", "Refund, posting and notification share a request identifier.")
    put(
        root,
        diagram,
        f"Payments / Refund and Accounting / Posting map to {CORE}. "
        f"Notifications maps to {PORT}. The project owner maintains the request identity contract.",
    )
    pass_stage(root, 0, '[[sources]]\nid="brief"\npath="source.txt"')
    pass_stage(
        root,
        1,
        f'requirements=["R1","R2","R3"]\n[[coverage]]\nsource="brief"\nmember="source.txt"\n'
        f'ranges=[[0,{len(material.encode())}]]\nrequirements=["R1","R2","R3"]\n'
        'finding="Refund/ledger share a receipt; notify separately; one ID across all three."',
    )
    pass_stage(
        root,
        2,
        'goal="Refund"\nboundaries="Ledger and clients"\njourney="Submit"\nfailure="No repeat"\n',
        inputs=[diagram],
    )
    pass_stage(
        root,
        3,
        f'[[areas]]\nid="{CORE}"\nrequirements=["R1"]\nownership="Funds"\ncontract="Register"\nmaturity="detailed"\n'
        f'[[areas]]\nid="{PORT}"\nrequirements=["R2"]\nownership="Clients"\ncontract="Notify"\nmaturity="outline"\n'
        '[[shared]]\nowner="Project owner"\nrequirements=["R3"]\ncontract="Keep a stable request ID"\n'
        'participants=["Refund","Posting","Notifications"]\n',
        inputs=[diagram],
    )
    assert state(root)["areas"] == sorted([CORE, PORT])
    pilot.draft()
    pass_stage(
        root,
        4,
        f'area="{CORE}"\nscope="Ledger"\ncontract="Register refund"\n'
        'acceptance="One receipt"\nfailure="No duplicate"\n',
        CORE,
        inputs=[f"modules/{CORE}/spec/SPEC.md"],
    )
    return pilot


def test_new_project_dispatches_only_ready_area(tmp_path):
    pilot = ready_project(tmp_path)
    root = pilot.root
    pilot.synthetic_review()
    pilot.approve("fixture owner approved the independently tested design baseline")
    base = git(root, "rev-parse", "HEAD")
    assert state(root, "--area", PORT)["status"] == "needs-material"
    refusal = pilot.run("spawn", PORT, "--root", root, expected=1)
    assert "S4 needs-material" in refusal.stderr
    assert not pilot.worktree(PORT).exists()
    pilot.run("spawn", CORE, "--root", root)
    assert git(pilot.worktree(CORE), "rev-parse", "HEAD") == base
    assert git(pilot.worktree(CORE), "symbolic-ref", "--short", "HEAD") == "feat/" + CORE.replace("/", "-")


def test_s4_change_expires_only_affected_area_s5_approval(tmp_path):
    pilot = ready_project(tmp_path)
    root = pilot.root
    pass_stage(
        root,
        4,
        f'area="{PORT}"\nscope="Notify"\ncontract="Receive event"\n'
        'acceptance="One message"\nfailure="Retain receipt"\n',
        PORT,
        inputs=[f"modules/{PORT}/spec/SPEC.md"],
    )
    old = pilot.inspect()
    assert set(old["readiness_areas"]) == {CORE, PORT}
    pilot.synthetic_review()
    pilot.approve("fixture owner accepts version one")
    # Authorize a conflicting new contract in just one area while S5 still refers to version one.
    body = (root / f"{BASE}/areas/{CORE}/s4.toml").read_text().split("area=", 1)[1]
    core, draft = send(
        root,
        4,
        "area=" + body.replace("Register refund", "Wait for operator approval"),
        CORE,
        inputs=[f"modules/{CORE}/spec/SPEC.md"],
    )
    reports = review(root, core, draft, state(root, "--area", CORE)["fingerprint"])
    decision(root, core, reports, "approve-next")
    new = pilot.inspect()
    assert new["fingerprint"] != old["fingerprint"]
    assert new["readiness_areas"][PORT] == old["readiness_areas"][PORT]
    assert new["readiness_areas"][CORE] != old["readiness_areas"][CORE]
    pilot.run("design", "approve", "--decision", "reuse earlier S5 review", "--root", root, expected=1)
    verify = pilot.run("design", "verify", "--root", root)
    eligible = next(line for line in verify.stdout.splitlines() if "适用的 S4 区域" in line)
    assert PORT in eligible and CORE not in eligible
    refused = pilot.run("spawn", CORE, "--root", root, expected=1)
    assert "S5" in refused.stderr and not pilot.worktree(CORE).exists()
    pilot.run("spawn", PORT, "--root", root)
    assert pilot.worktree(PORT).is_dir()
    pilot.synthetic_review()
    pilot.approve("fixture owner accepts revised S5 after new independent review")
    pilot.run("spawn", CORE, "--root", root)
    assert git(pilot.worktree(CORE), "rev-parse", "HEAD") == git(root, "rev-parse", "HEAD")


def test_shared_accountability_cannot_duplicate_or_lose_requirements(tmp_path):
    pilot = ready_project(tmp_path)
    root = pilot.root
    stage = root / BASE / "s3.toml"
    original = stage.read_text()
    for refs in ('["R1","R3"]', '["missing"]'):
        stage.write_text(original.replace('requirements=["R3"]', f"requirements={refs}"))
        commit(root, "docs: test contradictory accountable assignments")
        result = state(root)
        assert result["status"] == "blocked"
        assert "主责" in result["next"] or "认领" in result["next"]
    all_shared = 'areas=[]\n[[shared]]\nowner="Project owner"\nrequirements=["R1","R2","R3"]\ncontract="Unified policy"'
    path, draft = send(root, 3, all_shared)
    audited = review(root, path, draft, state(root)["fingerprint"])
    decision(root, path, audited, "approve-next")
    assert state(root)["status"] == "no-areas"
    assert state(root)["areas"] == []
    assert pilot.run("design", "inspect", "--root", root, expected=1).returncode
