"""Stage gates, logical scope and incremental re-review through the public CLI."""

import json

import pytest
from blueprint_fixture import AREAS, CAP, S2, view
from brownfield_fixture import commit, git, put
from test_design_readiness import COVER, pass_stage, send, start, state


def test_stage_chain_and_regional_impact(repo):
    pass_stage(repo, 0, start(repo))
    pass_stage(repo, 1, COVER + CAP)
    pass_stage(repo, 2, S2)
    put(repo, "docs/decisions/refund.md", "# 退款决定\n由账务维护余额。")
    pass_stage(repo, 3, AREAS, inputs=("docs/decisions/refund.md",))
    old = git(repo, "rev-parse", "HEAD")
    initial = view(repo)
    assert [s["status"] for s in initial["stages"][:5]] == ["approved"] * 4 + ["needs-material"]
    assert initial["stages"][3]["groups"]["工程责任区"][0]["reconsider_if"]
    domains = initial["stages"][3]["groups"]["逻辑领域树"]
    assert domains[0]["areas"] == ["funds", "notify"] and domains[1]["areas"] == ["funds"]
    path = repo / "docs/architecture/readiness/s3.toml"
    path.write_text(path.read_text().replace('areas=["funds","notify"]', 'areas=["unknown"]'))
    commit(repo, "docs: break a logical to engineering link")
    assert state(repo)["status"] == "blocked"
    invalid = view(repo, "--since", old)
    assert "funds" in invalid["delta"]["areas"]["direct"] and "notify" in invalid["delta"]["areas"]["direct"]
    path.write_text(path.read_text().replace('areas=["unknown"]', 'areas=["funds","notify"]'))
    commit(repo, "docs: restore fixed mapping")
    put(repo, "unrelated.txt", "unrelated")
    commit(repo, "docs: unrelated")
    assert view(repo, "--since", old)["delta"]["changed"] == []
    send(repo, 4, 'area="funds"\nscope="refund"\ncontract="receive"\nacceptance="once"\nfailure="reject"', "funds")
    result = view(repo, "--since", old)
    assert result["stages"][4]["status"] == "by-area"
    impact = result["delta"]["areas"]
    assert list(impact["direct"]) == ["funds"] and list(impact["dependent"]) == ["notify"]
    assert not impact["unknown"]
    s1 = repo / "docs/architecture/readiness/s1.toml"
    s1.write_text(
        s1.read_text().replace("Refund plus an independent notification are required.", "PRIVATE revised finding")
    )
    commit(repo, "docs: revise only the interpretation of R1 and R2")
    revised = view(repo, "--since", old)
    reasons = revised["delta"]["areas"]["direct"]
    assert any("R1" in reason for reason in reasons["funds"])
    assert any("R2" in reason for reason in reasons["notify"])
    assert "PRIVATE revised finding" not in json.dumps(revised)
    put(repo, "source.txt", "changed")
    commit(repo, "docs: new source")
    changed = view(repo, "--since", old)
    assert changed["stages"][0]["status"] == "blocked"
    assert changed["stages"][3]["status"] == "upstream-unverified"


@pytest.mark.parametrize(
    "extra", [CAP.replace('parent="service"', 'parent="refund"'), CAP.replace('"R1","R2"', '"unknown"')]
)
def test_structure_cannot_be_approved_with_broken_links(repo, extra):
    pass_stage(repo, 0, start(repo))
    send(repo, 1, COVER + extra)
    assert state(repo)["status"] == "blocked"


def test_requirement_follows_logic_and_shared_mapping_to_dependent_areas(repo):
    pass_stage(repo, 0, start(repo))
    capabilities = """
[[capabilities]]
id="refund"
title="Process refund"
requirements=["R1"]
[[capabilities]]
id="status"
title="Record status"
requirements=["R2"]
"""
    pass_stage(repo, 1, COVER + capabilities)
    pass_stage(repo, 2, S2)
    domains = []
    for name in ("ledger", "notify", "courier", "delivery", "archive"):
        domains.append(
            f'[[areas]]\nid="{name}"\nownership="Own {name}"\ncontract="Publish {name}"\nmaturity="detailed"\n'
            + ('requirements=["R1"]\n' if name == "ledger" else "requirements=[]\n")
            + ('depends_on=["notify"]\n' if name == "delivery" else "")
        )
    domains.append(
        '[[shared]]\nid="status"\nowner="Coordinator"\ncontract="Publish status"\n'
        'requirements=["R2"]\nparticipants=["courier"]\n'
        '[[domains]]\nid="fulfillment"\ntitle="Fulfillment"\nrequirements=["R1"]\n'
        'areas=["ledger","notify"]\nshared=["status"]'
    )
    pass_stage(repo, 3, "\n".join(domains))
    before = git(repo, "rev-parse", "HEAD")
    path = repo / "docs/architecture/readiness/s1.toml"
    path.write_text(path.read_text().replace("Process refund", "Process a partial refund"))
    commit(repo, "docs: change only the R1 capability")
    delta = view(repo, "--since", before)["delta"]["areas"]
    assert set(delta["direct"]) == {"ledger", "notify", "courier"}
    assert any("主责" in why for why in delta["direct"]["ledger"])
    assert any("fulfillment" in why for why in delta["direct"]["notify"])
    assert any("status" in why and "参与" in why for why in delta["direct"]["courier"])
    assert delta["dependent"] == {"delivery": ["依赖受影响区域 notify"]}
    assert delta["without_identified_change"] == ["archive"] and not delta["unknown"]


def test_s4_quarantines_unbound_records_and_marks_each_area_gate(repo):
    pass_stage(repo, 0, start(repo))
    pass_stage(repo, 1, COVER)
    pass_stage(repo, 2, S2)
    put(repo, "docs/decisions/refund.md", "# 退款决定\n由账务维护余额。")
    pass_stage(repo, 3, AREAS, inputs=("docs/decisions/refund.md",))
    spec = 'scope="Refund"\ncontract="Request"\nacceptance="Trace"\nfailure="Stop"\n'
    for area in ("funds", "notify"):
        pass_stage(repo, 4, f'area="{area}"\n' + spec, area)
    assert view(repo)["stages"][4]["status"] == "approved"
    send(
        repo,
        4,
        'area="experimental"\n' + spec + '[[resolutions]]\nquestion="Fake?"\ndecision="Unregistered claim"',
        "experimental",
    )
    stage = view(repo)["stages"][4]
    assert stage["status"] == "by-area"
    assert {r["area"]: r["status"] for r in stage["groups"]["区域规格"]} == {"funds": "approved", "notify": "approved"}
    assert stage["groups"]["待处置区域记录"][0]["area"] == "experimental"
    assert "Unregistered claim" not in json.dumps(stage)
    send(
        repo,
        4,
        'area="funds"\n' + spec + '[[resolutions]]\nquestion="Impersonate?"\ndecision="Misplaced claim"',
        "notify",
    )
    stage = view(repo)["stages"][4]
    assert [r["area"] for r in stage["groups"]["区域规格"]] == ["funds"]
    assert {r["area"]: r["status"] for r in stage["groups"]["待处置区域记录"]} == {
        "experimental": "unregistered-area",
        "notify": "area-mismatch",
    }
    assert "Misplaced claim" not in json.dumps(stage)
