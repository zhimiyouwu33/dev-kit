"""Read stage records from Git; only a reviewed, authorized transition opens the next stage."""

import hashlib
import json
import tomllib

try:
    from . import readiness_inputs, requirement_review
    from .design_inputs import content, git, inventory, meaningful
    from .recovery_requirements import earlier
except ImportError:
    import readiness_inputs
    import requirement_review
    from design_inputs import content, git, inventory, meaningful
    from recovery_requirements import earlier

BASE = "docs/architecture/readiness"
START = BASE + "/s0.toml"
RESULTS = {"pass", "revise", "insufficient", "blocked"}
DECISIONS = {"approve-next", "discuss", "second-opinion", "defer"}
LATER = {
    "S5": "施工准备：沿 devkit design inspect / approve / verify 核定施工基线，再按获准区域运行 devkit spawn",
    "S6": "施工：按固定票与写权实施，使用 devkit handoff 交接",
    "S7": "集成：由独立审核人复核后按 devkit-integrate 接回",
    "S8": "验收：按 devkit-accept 对固定联合候选验收",
    "S9": "发布：依现有 devkit-release 审核、授权、发布和回读",
}


def enabled(root, revision, files):
    if START in files:
        return True
    if git(root, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise ValueError("浅克隆未见当前启用记录，无法核实以往是否启用；要裁决施工门禁需完整可达历史")
    return bool(git(root, "log", "-1", "--full-history", "--format=%H", revision, "--", START).strip())


def read(root, revision, path, files):
    readiness_inputs.regular(files, path)
    return tomllib.loads(content(root, revision, path))


def fixed_at(root, revision, pins):
    objects = inventory(root, revision)
    for path, oid in pins.items():
        if not path.startswith("intake:") and objects.get(path) not in {("100644", oid), ("100755", oid)}:
            raise ValueError(f"固定送审输入已变化：{path}")
    return objects


def fingerprint(pins):
    return hashlib.sha256(json.dumps(pins, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


def check_review(root, revision, files, pins, record, path, fp, author):
    submitted = record.get("revision")
    earlier(root, submitted, revision)
    fixed_at(root, submitted, pins)
    reviewer = readiness_inputs.field(record, "reviewer")
    if reviewer.casefold() == author.strip().casefold():
        raise ValueError("阶段须由作者之外的 Reviewer 独立审查")
    if record.get("fingerprint") != fp:
        raise ValueError("阶段内容、原文或上游决定已变化，需重新独审")
    outcome = record.get("result")
    if outcome not in RESULTS:
        raise ValueError("独审结果须为 pass / revise / insufficient / blocked")
    report = {}
    for p in readiness_inputs.labels(record, "evidence"):
        if p in pins or p.startswith(BASE + "/") and p.endswith(".toml"):
            raise ValueError("请提供独立审核正文，不可自引用阶段记录或送审输入")
        report[p] = readiness_inputs.regular(files, p)
        meaningful(content(root, revision, p), p)
    return {path: files[path][1], **report}, outcome


def walk(root, revision, area, *, approved=None):
    files = inventory(root, revision)
    result = {"revision": revision, "area": area, "stage": "S0", "status": "not-enabled", "next": "按需启用方案准备"}
    if not enabled(root, revision, files):
        return result
    if area is not None:
        readiness_inputs.area_name(area)
    ctx, previous = {}, {}
    clarification = {}
    for stage in range(5):
        branch = f"/areas/{area}" if stage == 4 else ""
        base = f"{BASE}{branch}/s{stage}"
        product, review, decision = (base + suffix for suffix in (".toml", "-review.toml", "-decision.toml"))
        result = {"revision": revision, "area": area, "stage": f"S{stage}", "record": product, **clarification}
        if stage == 4:
            result.update(areas=ctx["areas"], authorization=fingerprint(previous))
            if not ctx["areas"]:
                return {
                    **result,
                    "record": None,
                    "stage": "S3",
                    "status": "no-areas",
                    "next": "S3 已确认本轮全部为公共责任，没有待派发区域；需要新区域时先复核 S3",
                }
            if area is None:
                return {**result, "record": None, "status": "choose-area", "next": "选定单个区域后以 --area 继续"}
            if area not in ctx["areas"]:
                return {**result, "status": "blocked", "next": "回查已批准的 S3 区域图"}
        if product not in files:
            if stage == 1:
                result["defaults"] = {"clarification_policy": "v1"}
                return {
                    **result,
                    "status": "needs-material",
                    "next": f"准备 {product}，新完整流程采用 clarification_policy=v1",
                }
            return {**result, "status": "needs-material", "next": f"准备并提交 {product}"}
        try:
            data = read(root, revision, product, files)
            if stage == 1:
                requirement_review.adoption(root, revision, data)
                clarification = {
                    "clarification_gate": "pending" if "clarification_policy" in data else "legacy-unverified"
                }
                result.update(clarification)
            pins = {**readiness_inputs.validate(root, stage, data, files, ctx, area), product: files[product][1]}
            if any(p.startswith(BASE + "/") and p != product for p in pins):
                raise ValueError("阶段 inputs 请引用实际依据正文，审核及决定文件由程序绑定")
            pins.update(previous)
            fp = fingerprint(pins)
            result.update(fingerprint=fp, author=data["author"], inputs=data["inputs"])
            if stage == 1 and "clarification_policy" in data:
                requirement_review.retained_ids(root, revision, ctx["clarifications"])
                waiting = sorted(k for k, row in ctx["clarifications"].items() if row["status"] == "awaiting-user")
                if waiting:
                    return {
                        **result,
                        "status": "awaiting-user",
                        "awaiting_count": len(waiting),
                        "awaiting_ids": waiting[:10],
                        "next": f"按 requirements --id {waiting[0]} 查待答问题，取得真实答复后更新 S0、S1。",
                    }
            if review not in files:
                return {**result, "status": "needs-review", "next": f"从固定提交独立审核并提交 {review}"}
            record = read(root, revision, review, files)
            checked, outcome = check_review(root, revision, files, pins, record, review, fp, data["author"])
            if stage == 1 and "clarification_policy" in data:
                changed = git(
                    root,
                    "log",
                    "--full-history",
                    "-c",  # Pure joins can differ from an old parent without changing any reviewed input.
                    "--format=",
                    "--name-only",
                    f"{record['revision']}..{revision}",
                    "--",
                    *(p for p in pins if not p.startswith("intake:")),
                )
                if changed.strip():
                    raise ValueError("送审后可达历史中的澄清或上游依据已变动，须在当前合并依据上重新独审")
            requirement_review.topics(stage, record, outcome, ctx)
            result.update(
                review=outcome, reviewer=record["reviewer"], submitted=record["revision"], evidence=record["evidence"]
            )
            result["review_fingerprint"] = fingerprint({**pins, **checked})
            if outcome != "pass":
                return {**result, "status": outcome, "next": "按独审原文处理当前阶段，再送定向复核"}
            if decision not in files:
                return {**result, "status": "needs-decision", "next": f"由负责人决定，仅获准后登记 {decision}"}
            choice = read(root, revision, decision, files)
            reviewed = choice.get("review_revision")
            earlier(root, reviewed, revision)
            earlier(root, record["revision"], reviewed)
            fixed_at(root, reviewed, {**pins, **checked})
            if choice.get("review_fingerprint") != result["review_fingerprint"]:
                raise ValueError("负责人决定未绑定本阶段、本区域的实际独审指纹")
            readiness_inputs.field(choice, "owner")
            readiness_inputs.field(choice, "basis")
            action = choice.get("decision")
            if action not in DECISIONS:
                raise ValueError("负责人决定须为 approve-next / discuss / second-opinion / defer")
            result.update(owner=choice["owner"], decision=action, basis=choice["basis"], review_revision=reviewed)
            if action != "approve-next":
                return {**result, "status": action, "next": "按已记录的负责人决定停在当前阶段"}
            if stage == 1 and "clarification_policy" in data:
                clarification = {"clarification_gate": "v1-passed"}
                result.update(clarification)
            if stage == 1 and "ledger_items" in ctx and not ctx["requirements"]:
                return {
                    **result,
                    "status": "no-selected",
                    "next": "本轮 S1 整理已审定，没有入选需求。可按 ID 回查；有新依据时修订 S1 再送审。",
                }
            previous = {**pins, **checked, decision: files[decision][1]}
            if approved is not None:
                approved.append(dict(result))
        except (ValueError, TypeError, KeyError, OSError) as exc:
            return {**result, "status": "blocked", "next": str(exc)}
    return {
        **result,
        "stage": "S5",
        "status": "ready",
        "authorization": fingerprint(previous),
        "next": LATER["S5"],
        "following": LATER,
    }


def assess(root, revision, area=None):
    state = walk(root, revision, area)
    state["actor"] = {
        "awaiting-user": "项目负责人与用户",
        "needs-review": "独立审核人",
        "needs-decision": "项目负责人",
        "choose-area": "项目负责人及区域设计人",
        "second-opinion": "受邀独立审核人",
        "discuss": "项目负责人与设计人",
        "defer": "项目负责人",
        "ready": "获准区域的施工准备负责人",
    }.get(state["status"], "方案负责人")
    return state


def require(root, revision, area):
    state = assess(root, revision, area)
    if state["status"] == "not-enabled":
        return None
    if state["status"] != "ready":
        raise ValueError(f"方案准备 {state['stage']} {state['status']}：{state['next']}")
    return state["authorization"]


def ready_scopes(root, revision):
    state = assess(root, revision)
    if state["status"] == "not-enabled":
        return None, {}
    if state["status"] == "choose-area":
        ready = {}
        for area in state["areas"]:
            local = assess(root, revision, area)
            if local["status"] == "ready":
                ready[area] = local["authorization"]
        if ready:
            return state["authorization"], ready
    raise ValueError(f"方案准备 {state['stage']} {state['status']}：{state['next']}")


def design_fingerprint(plan, identity, scopes):
    public = fingerprint(identity)
    plan["_readiness_areas"] = scopes
    plan["_readiness_public"] = public
    return fingerprint([public, scopes]) if scopes else public


def approved_fingerprint(plan, approval, submitted, area):
    current = plan["_readiness_areas"]
    if not current:
        return submitted
    original = approval.get("readiness_areas", {})
    eligible = {node: value for node, value in current.items() if original.get(node) == value}
    if not eligible or (area is not None and area not in eligible):
        raise ValueError("本区 S4 与 S5 送审依据不同，须核对施工规格并重新独审、批准和验证")
    plan["_readiness_areas"] = eligible
    # Unchanged areas retain their S5 review. Changed public inputs still change this fingerprint.
    return fingerprint([plan["_readiness_public"], original])


def dispatch(root, revision, area, *, continuing=False):
    target = require(root, revision, area)
    if continuing:
        return
    current = git(root, "rev-parse", "--verify", "HEAD").decode().strip()
    # The remote default distinguishes the active branch from a historical main.
    refs = git(
        root, "for-each-ref", "--format=%(refname) %(objectname) %(symref)", "refs/heads", "refs/remotes/origin/HEAD"
    )
    branches = {}
    remote_default = remote_tip = None
    for line in refs.decode().splitlines():
        name, oid, *symref = line.split()
        if name.startswith("refs/heads/"):
            branches[name.removeprefix("refs/heads/")] = oid
        elif name == "refs/remotes/origin/HEAD" and symref:
            remote_default = symref[0].removeprefix("refs/remotes/origin/")
            remote_tip = oid
    authority = branches.get(remote_default) or remote_tip or branches.get("main")
    if authority is None:
        primary = git(root, "worktree", "list", "--porcelain", "-z").split(b"\0\0", 1)[0]
        authority = next((line[5:].decode() for line in primary.split(b"\0") if line.startswith(b"HEAD ")), current)
    for candidate in dict.fromkeys((current, authority)):
        if candidate == revision:
            continue
        active = require(root, candidate, area)
        if active and active != target:
            raise ValueError("新派发的基点与当前区域批准不同；请按最新决定确认派发基点")
