"""Regression cases for preserving a reviewed S1 and using one effective S2 tree."""

import copy

import pytest

from devkit.runtime import design_chain


def feature(ident, reqs, **extra):
    return {
        "id": ident,
        "title": ident,
        "kind": "capability",
        "tier": "unknown",
        "basis": "Await local usage records",
        "priority": "high",
        "necessity": "required for recovery",
        "maturity": "outline",
        "depends_on": [],
        "requirements": reqs,
        **extra,
    }


def inputs():
    nodes = [feature("repair", []), feature("service", []), feature("return", ["R1"], parent="service", kind="feature")]
    ctx = {"requirements": {"R1", "R2"}, "draft_capabilities": nodes, "capability_base": "fixed"}
    design = {
        "capability_base": "fixed",
        "capability_changes": [{**nodes[-1], "parent": "repair", "op": "replace", "reason": "Owner reviews returns"}],
        "components": ["desk", "register"],
        "relationships": [
            {
                "id": "save",
                "source": "desk",
                "target": "register",
                "writer": "register",
                "contract": "one receipt",
                "requirements": ["R1"],
            }
        ],
        "failure_sequence": [{"interface": "save", "event": "lost receipt", "recovery": "read by request"}],
        "constraints": [{"id": "retries", "requirements": ["R2"], "acceptance": "one record after retry"}],
    }
    return ctx, design


def test_reparent_and_transverse_constraint_preserve_immutable_s1():
    ctx, design = inputs()
    original = copy.deepcopy(ctx["draft_capabilities"])
    design_chain.global_design(design, ctx)
    assert ctx["draft_capabilities"] == original
    assert ctx["features"]["return"]["parent"] == "repair"


@pytest.mark.parametrize("defect", ["base", "cycle", "orphan", "unknown", "unmapped", "repeat", "interface", "writer"])
def test_design_fails_closed_on_invalid_delta(defect):
    ctx, design = inputs()
    if defect == "base":
        design["capability_base"] = "stale"
    if defect in ("cycle", "orphan"):
        design["capability_changes"][0]["parent"] = "return" if defect == "cycle" else "missing"
    if defect == "unknown":
        design["capability_changes"][0]["requirements"] = ["new"]
    if defect == "unmapped":
        design["constraints"] = []
    if defect == "repeat":
        design["capability_changes"] *= 2
    if defect == "interface":
        design["failure_sequence"][0]["interface"] = "missing"
    if defect == "writer":
        design["relationships"][0]["writer"] = "ghost"
    with pytest.raises(ValueError):
        design_chain.global_design(design, ctx)


def test_two_logical_domains_share_a_workspace_and_interface_ownership():
    ctx, design = inputs()
    design_chain.global_design(design, ctx)
    owner = {"id": "desk", "requirements": ["R1"], "interfaces": []}
    shared = {"id": "retry", "requirements": ["R2"], "participants": ["desk"], "interfaces": ["save"]}
    domain = {"areas": ["desk"], "reason": "owns receipts", "alternative": "absorb", "reconsider_if": "new writer"}
    domains = [
        {**domain, "id": "service", "capabilities": ["service"]},
        {**domain, "id": "returns", "capabilities": ["repair", "return"]},
    ]
    s3 = {"areas": [owner], "shared": [shared], "domains": domains}
    design_chain.scope_design(s3, ctx)
    assert ctx["area_requirements"] == {"desk": {"R1", "R2"}}
    assert ctx["area_interfaces"] == {"desk": {"save"}}
    owner["interfaces"] = ["save"]
    with pytest.raises(ValueError, match="主责"):
        design_chain.scope_design(s3, ctx)


def test_multi_node_prerequisite_cycle_is_rejected():
    ctx, design = inputs()
    ctx["draft_capabilities"][0]["depends_on"] = ["service"]
    ctx["draft_capabilities"][1]["depends_on"] = ["repair"]
    with pytest.raises(ValueError, match="依赖包含循环"):
        design_chain.global_design(design, ctx)
