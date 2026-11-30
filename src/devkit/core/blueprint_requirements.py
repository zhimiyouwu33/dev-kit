"""Compare requirement-specific design inputs without exporting source text or locators."""

from devkit.runtime import design_readiness, requirement_assessment, requirement_clarification, requirements_ledger
from devkit.runtime.design_inputs import inventory


def identities(root, revision):
    files = inventory(root, revision)
    path = design_readiness.BASE + "/s1.toml"
    if path not in files:
        return {}
    stage = design_readiness.read(root, revision, path, files)
    if "ledger" not in stage:
        return {}
    ledger = requirements_ledger.load(root, files[stage["ledger"]][1])
    entries = {e["id"]: e for e in ledger}
    if "assessment" not in stage:
        return entries
    data = requirement_assessment.load(root, stage, files)
    studies = requirement_assessment.assessments(data, stage, entries, files)
    links = requirement_assessment.relations(data, entries)
    dispositions = requirement_clarification.clarifications(data, stage, entries)
    result = {}
    for ident, entry in entries.items():
        study = studies[ident]
        evidence = {p: files[p][1] for p in study["evidence"]}
        relations = [r for r in links if ident in (r["source"], r["target"])]
        result[ident] = (entry, study, evidence, relations, dispositions.get(ident))
    return result
