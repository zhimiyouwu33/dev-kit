"""Run the scopes and shared journeys selected by a fixed design."""

try:
    from . import run_tests
except ImportError:
    import run_tests


def local_checks(root, plan):
    scopes = {scope for area in plan.get("local_specs", {}).values() for scope in area["checks"]}
    reports = run_scopes(root, sorted(scopes), strict=True)
    reports.extend(run_tests.named_cases(root, plan.get("_case_ids", set())))
    return reports


def run_scopes(root, scopes, *, strict=False):
    reports = []
    for scope in scopes:
        result = run_tests.run(root, [scope], case_scope=scope)
        print("\n".join(result.lines))
        if result.code or not (result.counts or {}).get("passed") or (strict and result.counts["skipped"]):
            raise ValueError(f"共同旅程或源码边界未通过：{scope}")
        reports.append({"scope": scope, "counts": result.counts, "output": result.lines})
    return reports


def check_journeys(root, plan):
    run_scopes(root, [*plan.get("boundary_tests", []), plan["scope"]])
