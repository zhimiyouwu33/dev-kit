"""投影固定设计与已有交接、候选、验收、发布凭据；不会调用施工或发布操作。"""

import json
import re
import tomllib

from devkit.core import lockfile
from devkit.runtime import brownfield_gate, design_gate, handoff_check, ownership, ticket_lanes, treelib
from devkit.runtime import git_assist_lib as lib
from devkit.runtime.design_inputs import content, git, path_name, strings

ERRORS = (ValueError, KeyError, TypeError, OSError)
REGULAR = {"100644", "100755"}


def artifact(stage, files, path):
    entry = files.get(path)
    if entry and entry[0] in REGULAR:
        stage["evidence"][path] = entry[1]
        return True
    return False


def row(stage, group, **values):
    stage["groups"].setdefault(group, []).append(values)


def layout_view(root, revision, files, stages):
    stage = stages[5]
    nodes, plan = [], {}
    if artifact(stage, files, design_gate.TREE):
        nodes, status = treelib.parse_tree_text(content(root, revision, design_gate.TREE))
        if status != "已确认":
            nodes = []
            stage["gaps"].append("拆分树尚未确认，模板节点不能用作实际工作区。")
    if artifact(stage, files, design_gate.LAYOUT):
        plan = tomllib.loads(content(root, revision, design_gate.LAYOUT))
        stage["status"] = "design-recorded"
        for k in ("architecture", "flow"):
            p = plan.get(k)
            if isinstance(p, str):
                if artifact(stages[2], files, p):
                    row(stages[2], "架构图与运行流", kind=k, path=p)
                else:
                    stages[2]["gaps"].append(f"缺少 {k} 固定图源。")
        for path in strings(plan.get("shared", []), "shared", empty=True):
            row(stage, "设计公共写域", path=path_name(path), ownership="布局声明的公共写域")
        for k in ("targets", "retain", "retire"):
            for path in plan.get(k, []):
                path_name(path)
                present = any(ownership.under(p, path) for p in files)
                row(stage, "目标目录", kind=k, path=path)
                row(stages[7], "目录对账", kind=k, path=path, present=present, matches=(k == "retire") != present)
        for edge in plan.get("public_edges", []):
            row(stages[3], "施工节点公开依赖", **{k: edge[k] for k in ("caller", "provider", "interface")})
        for k in ("scope", "fitness_tests", "candidate_tests", "boundary_tests"):
            paths = [plan[k]] if k == "scope" and k in plan else plan.get(k, [])
            for p in paths:
                path_name(p)
                row(stages[8], "设计指定的验证", kind=k, path=p)
                artifact(stages[8], files, p)
    if design_gate.ready_path(root, revision).is_file():
        try:
            design_gate.require_ready(root, revision)
            stage["status"] = "baseline-verified"
        except ERRORS:
            stage["status"] = "blocked"
            stage["gaps"].append("本机设计验证回执与当前输入不匹配。")
    artifact(stage, files, design_gate.REVIEW)
    artifact(stage, files, ownership.CONFIG)
    mapping = ownership.load(root, revision)
    for n in nodes:
        row(
            stage,
            "施工节点",
            id=n.id,
            ownership=n.desc,
            branch=n.branch,
            depends_on=n.deps,
            roots=ownership.roots(mapping, n.id) if not n.all_deps and (mapping is None or n.id in mapping) else [],
            all_deps=n.all_deps,
        )
        artifact(stages[4], files, f"modules/{n.id}/spec/SPEC.md")
    return nodes


def implementation(root, revision, files, stages, nodes):
    worktrees = lib.worktrees(root)
    for n in nodes:
        for branch in [lib.feat_branch(n.id), *ticket_lanes.branches(root, n.id)]:
            wt = worktrees.get(branch)
            if wt is None:
                continue
            if not wt.is_dir() or lib.git("symbolic-ref", "--short", "HEAD", cwd=wt).stdout.strip() != branch:
                continue
            tip = ownership.commit(root, "refs/heads/" + branch)
            if not lib.is_ancestor(revision, tip, root):
                continue
            observed = {
                "area": n.id,
                "branch": branch,
                "base": revision,
                "tip": tip,
                "authority": "Git 观察；写者与派发授权待核",
            }
            try:
                pointer, lease = ticket_lanes.read_pointer(wt)
                if lease["base"] == revision and lease["node"] == n.id:
                    observed.update(ticket=lease["ticket"], dispatch=pointer, authority="固定基点已有派发记录")
            except ERRORS:
                pass
            row(stages[5], "已登记独立工作区", **observed)
            if tip != revision:
                row(stages[6], "本机施工分支", **observed)
                stages[6]["status"] = "implementation-observed"
        p = f"modules/{n.id}/HANDOFF.md"
        if not artifact(stages[6], files, p):
            continue
        source = content(root, revision, p)
        parts = handoff_check.sections(source)
        if "{{" not in source and all(handoff_check.has_content(parts.get(k, "")) for k in handoff_check.SECTIONS):
            row(stages[6], "交接记录", area=n.id, path=p)
            stages[6]["status"] = "handoff-recorded"


def release_view(root, revision, files, stage):
    if not artifact(stage, files, lockfile.LOCK_NAME):
        return None
    lock = lockfile.parse(content(root, revision, lockfile.LOCK_NAME))
    if not re.fullmatch(r"\d+\.\d+\.\d+", lock.release):
        return None
    tag = "refs/tags/release/v" + lock.release
    if not lib.ref_exists(tag, root):
        stage["gaps"].append("本机没有对应的发布标签，无法核实锁文件。")
        return None
    tagged = ownership.commit(root, tag)
    if not lib.is_ancestor(tagged, revision, root):
        stage["gaps"].append("发布标签未落在所查提交的历史上。")
        return None
    if git(root, "rev-parse", f"{tagged}:release.lock").decode().strip() != files["release.lock"][1]:
        raise ValueError("发布锁文件与标签不符")
    match = re.search(r" @ ([0-9a-f]{40,64}) \(passed=([1-9][0-9]*), skipped=([0-9]+)\)", lock.verified_by)
    if not match or not lib.is_ancestor(match[1], tagged, root):
        raise ValueError("发布锁缺少可达的受验版本")
    stage["status"] = "local-release-snapshot"
    row(
        stage,
        "本地发布快照",
        release=lock.release,
        tag=tag.removeprefix("refs/tags/"),
        revision=tagged,
        tested=match[1],
        passed=int(match[2]),
        skipped=int(match[3]),
        modules=lock.modules,
        contracts=lock.contracts,
    )
    stage["gaps"].append("远端发布及下载回读由发布流程单独核实。")
    return match[1] if tagged == revision else None


def candidate(root, revision, stages):
    directory = brownfield_gate.store(root) / "candidates"
    path = directory / (revision + ".json")
    if not path.is_file():
        return
    record = json.loads(path.read_bytes())
    base, selected = record["base"], record["selected"]
    if (
        record["revision"] != revision
        or type(record["passed"]) is not bool
        or not isinstance(selected, dict)
        or not selected
        or not lib.is_ancestor(base, revision, root)
        or ownership.commit(root, base) != base
    ):
        raise ValueError("候选身份与固定提交不符")
    for area, tip in sorted(selected.items()):
        if (
            not isinstance(tip, str)
            or ownership.commit(root, tip) != tip
            or not lib.is_ancestor(tip, revision, root)
            or not lib.is_ancestor(base, tip, root)
        ):
            raise ValueError("候选区域或提交关联不符")
        row(stages[7], "已选区域提交", area=area, base=base, tip=tip, revision=revision)
    diffs = ownership.diff_paths(root, base, revision)
    row(stages[7], "候选 Git 差异", base=base, revision=revision, changed_count=len(diffs))
    stages[7]["status"] = "candidate-observed"
    counts = {}
    if record["passed"]:
        reports = record.get("full_tests")
        if not isinstance(reports, list):
            raise ValueError("候选缺少测试摘要")
        pattern = r"测试：通过（通过 ([1-9][0-9]*)，失败 0，错误 0，跳过 ([0-9]+)，用时 [0-9.]+s，退出码 0）"
        matched = [m for line in reports if isinstance(line, str) and (m := re.fullmatch(pattern, line))]
        if len(matched) != 1:
            raise ValueError("全量测试摘要缺少非空通过数或成功退出码")
        counts = {"passed_count": int(matched[0][1]), "skipped": int(matched[0][2])}
    row(stages[8], "本机候选回执", revision=revision, passed=record["passed"], selected=sorted(selected), **counts)
    stages[8]["status"] = "candidate-tests-passed" if record["passed"] else "candidate-unverified"
    for test in record.get("regional_tests", []):
        counts = test.get("counts", {})
        row(
            stages[8],
            "已运行区域验证",
            scope=test.get("scope") or test.get("nodeid"),
            **{k: counts[k] for k in ("passed", "skipped", "errors", "failures") if k in counts},
        )


def collect(root, revision, files, stages):
    nodes = []
    try:
        nodes = layout_view(root, revision, files, stages)
        implementation(root, revision, files, stages, nodes)
    except ERRORS:
        stages[5]["status"] = "blocked"
        stages[5]["gaps"].append("目录、逻辑节点与所有权记录无法核实；在项目内核对 design inspect。")
    released = None
    try:
        released = release_view(root, revision, files, stages[9])
    except ERRORS:
        stages[9]["status"] = "blocked"
        stages[9]["gaps"].append("发布标签、锁文件与受验提交不一致。")
    try:
        candidate(root, released or revision, stages)
    except ERRORS:
        stages[7]["status"] = stages[8]["status"] = "blocked"
        stages[8]["gaps"].append("候选回执或其区域提交不可核实。")
    for p in sorted(files):
        if p.startswith("docs/requirements/changes/") and p.endswith("/acceptance.md"):
            artifact(stages[8], files, p)
    stages[8]["gaps"].append("负责人签收须核对对应候选的实际决定。")
