"""Produce a bounded handoff for one area from the verified S3 design."""

from devkit.core.blueprint_records import fields, rows
from devkit.runtime import design_chain, design_readiness
from devkit.runtime.design_inputs import inventory


def area_packet(root, revision, area):
    state = design_readiness.assess(root, revision, area)
    upstream_ready = state["stage"] == "S5" or (state["stage"] == "S4" and area in state.get("areas", []))
    if not upstream_ready:
        raise ValueError(f"无法移交此区域：{state['stage']} {state['status']} {state['next']}")
    files = inventory(root, revision)
    base = design_readiness.BASE

    def read(name):
        return design_readiness.read(root, revision, f"{base}/{name}.toml", files)

    s1, s2, s3 = [read(f"s{i}") for i in (1, 2, 3)]
    if "assessment" not in s1:
        raise ValueError("区域设计小包需要已采用完整研判的固定上游；旧项目可导出全局蓝图")
    owner = next(a for a in s3["areas"] if a["id"] == area)
    shared = [r for r in s3.get("shared", []) if area in r.get("participants", [])]
    reqs = set(owner["requirements"])
    interfaces = set(owner["interfaces"])
    for r in shared:
        reqs.update(r["requirements"])
        interfaces.update(r["interfaces"])
    edges = [r for r in s2["relationships"] if r["id"] in interfaces]
    for r in edges:
        reqs.update(r["requirements"])
    shared_ids = {r["id"] for r in shared}
    domains = [d for d in s3["domains"] if area in d["areas"] or shared_ids.intersection(d.get("shared", []))]
    capabilities = design_chain.effective_capabilities(s1.get("capabilities", []), s2.get("capability_changes", []))
    by_id = {c["id"]: c for c in capabilities}
    selected = {c["id"] for c in capabilities if reqs.intersection(c["requirements"])}
    for ident in tuple(selected):
        while parent := by_id[ident].get("parent"):
            if parent in selected:
                break
            selected.add(parent)
            ident = parent
    packet = {
        "schema": "devkit.area-handoff/1",
        "revision": revision,
        "area": area,
        "stage": state["stage"],
        "status": state["status"],
        "next": state["next"],
        "actor": state["actor"],
        "journey": s2["journey"],
        "global_failure": s2["failure"],
        "owner": fields(owner, "ownership", "contract", "depends_on"),
        "requirements": sorted(reqs),
        "capabilities": [
            {
                **fields(c, "id", "title", "parent", "tier", "priority"),
                "requirements": [ident for ident in c["requirements"] if ident in reqs],
            }
            for c in capabilities
            if c["id"] in selected
        ],
        "domains": [fields(d, "id", "title", "reason", "alternative", "reconsider_if") for d in domains],
        "shared": [fields(r, "id", "owner", "contract", "participants", "interfaces") for r in shared],
        "interfaces": [fields(r, "id", "source", "target", "contract", "writer", "requirements") for r in edges],
        "failure_sequence": [
            fields(r, "interface", "event", "recovery") for r in s2["failure_sequence"] if r["interface"] in interfaces
        ],
        "constraints": [
            fields(r, "id", "requirements", "acceptance")
            for r in rows(s2, "constraints")
            if reqs.intersection(r["requirements"])
        ],
        "questions": [
            fields(q, "question", "scope", "owner", "blocking")
            for q in rows(s2, "questions")
            if q.get("scope") in {area, "global"}
        ],
        "s3_record": f"{base}/s3.toml",
        "source_lookup": "devkit requirements --at <revision> --id <requirement>",
        "design_status": "目标设计；实际运行和施工授权沿相应阶段查证",
    }
    spec_path = f"areas/{area}/s4"
    if state["stage"] == "S5" and state["status"] == "ready":
        spec = read(spec_path)
        packet["approved_spec"] = fields(spec, "scope", "contract", "acceptance", "failure", "target_paths")
        packet["spec_record"] = f"{base}/{spec_path}.toml"
    return packet
