"""固定设计输入、独立审核与批准。只读取指定提交的 Git 对象。"""

import hashlib
import json
import os
import re
import subprocess
import tomllib
from pathlib import PurePosixPath

try:
    from . import brownfield_gate, ownership, treelib
except ImportError:
    import brownfield_gate
    import ownership
    import treelib

LAYOUT = "docs/architecture/layout.toml"
OVERVIEW = "docs/architecture/00-overview.md"
TREE = "docs/architecture/tree.md"
REVIEW = "docs/architecture/design-review.toml"
REQUIRED = ("architecture", "flow", "policy", "scope")


def git(root, *args):
    r = subprocess.run(["git", "--literal-pathspecs", *args], cwd=root, capture_output=True)
    if r.returncode:
        raise ValueError(f"无法读取固定设计输入 {args[-1]}")
    return r.stdout


def path_name(value):
    if not isinstance(value, str) or not value or value == ".":
        raise ValueError("设计路径必须是仓库内的相对路径")
    p = PurePosixPath(value)
    if p.is_absolute() or value != str(p) or any(x in {".git", ".."} for x in p.parts) or "\\" in value:
        raise ValueError(f"无效设计路径 {value}")
    return value


def content(root, revision, path):
    return git(root, "show", f"{revision}:{path_name(path)}").decode()


def inventory(root, revision):
    rows = git(root, "ls-tree", "-rz", revision)
    files = {}
    for row in rows.split(b"\0"):
        if row:
            meta, name = row.split(b"\t", 1)
            mode, _, oid = meta.decode().split()
            files[os.fsdecode(name)] = (mode, oid)
    return files


def strings(value, field, *, empty=False):
    if (
        not isinstance(value, list)
        or (not value and not empty)
        or not all(isinstance(s, str) and s.strip() for s in value)
    ):
        raise ValueError(f"{field} 需要有效列表")
    return value


def meaningful(text, path):
    if not text.strip() or re.search(r"\{\{[^}]+\}\}|^\s*(?:TODO|TBD|待填写)\s*$|草稿 / 已确认", text, re.M):
        raise ValueError(f"设计文件为空或残留占位：{path}")


def snapshot(root, revision):
    files = inventory(root, revision)
    plan = tomllib.loads(content(root, revision, LAYOUT))
    if (
        plan.get("route") not in ("new", "existing")
        or not isinstance(plan.get("author"), str)
        or not plan["author"].strip()
    ):
        raise ValueError("layout.toml 需声明 route（new/existing）与 author")
    target = [path_name(p) for p in strings(plan.get("targets"), "targets")]
    shared = [path_name(p) for p in strings(plan.get("shared"), "shared", empty=True)]
    mapping = ownership.load(root, revision)
    nodes, status = treelib.parse_tree_text(content(root, revision, TREE))
    expected = {
        n.id
        for n in nodes
        if not n.all_deps and n.type != "集成" and not any(m.id.startswith(n.id + "/") for m in nodes)
    }
    if mapping is None:
        if plan["route"] == "existing":
            raise ValueError("存量项目需要显式 ownership.toml")
        mapping = {node: [] for node in expected}
    if not expected or status != "已确认" or set(mapping) != expected:
        raise ValueError("已确认的拆分树与叶节点写域不一致")
    for node in mapping:
        for p in ownership.roots(mapping, node):
            if any(ownership.under(s, p) or ownership.under(p, s) for s in shared):
                raise ValueError(f"共享路径与区域写域冲突：{p}")
    known_roots = shared + [p for node in mapping for p in ownership.roots(mapping, node)]
    for p in target:
        if not any(ownership.under(p, k) for k in known_roots):
            raise ValueError(f"目标路径没有明确所有者：{p}")
    paths = {LAYOUT, OVERVIEW, TREE, "docs/engineering.md", "toolkit/agents.toml"}
    if ownership.CONFIG in files:
        paths.add(ownership.CONFIG)
    roles = REQUIRED + (("migration", "as_is") if plan["route"] == "existing" else ())
    check_files = strings(plan.get("boundary_tests", []), "boundary_tests", empty=not plan.get("public_edges"))
    paths.update(path_name(p) for p in check_files)
    if (brownfield_gate.store(root) / "source.json").exists() and plan["route"] != "existing":
        raise ValueError("接管副本需按 existing 路线登记现状与迁移")
    paths.update(path_name(plan.get(k)) for k in roles)
    scope = plan["scope"]
    if scope not in files:
        children = {p for p in files if p.startswith(scope + "/")}
        if not children:
            raise ValueError(f"验收范围为空：{scope}")
        paths.remove(scope)
        paths.update(children)
    paths.update(path_name(p) for p in strings(plan.get("inputs", []), "inputs", empty=True))
    paths.update(f"modules/{node}/spec/SPEC.md" for node in mapping)
    for name in files:
        if name.startswith(("contracts/", "toolkit/upstream/")) and not name.startswith("contracts/_"):
            paths.add(name)
    fixed = {}
    for p in paths:
        if p == REVIEW or p not in files or files[p][0] not in ("100644", "100755"):
            raise ValueError(f"需要独立的、已提交的普通设计文件：{p}")
        fixed[p] = files[p][1]
        if p in (OVERVIEW, TREE) or p.startswith("modules/") or p in [plan[k] for k in roles]:
            meaningful(content(root, revision, p), p)
    fingerprint = hashlib.sha256(json.dumps(fixed, sort_keys=True).encode()).hexdigest()
    return plan, fixed, fingerprint


def storage(root):
    return brownfield_gate.store(root).parent / "design" / "approval.json"


def review(root, revision, plan, fingerprint):
    data = tomllib.loads(content(root, revision, REVIEW))
    if inventory(root, revision).get(REVIEW, ("",))[0] not in ("100644", "100755"):
        raise ValueError("独立审核必须是普通文件")
    reviewer = data.get("reviewer")
    if not isinstance(reviewer, str) or not reviewer.strip() or reviewer.strip() == plan["author"].strip():
        raise ValueError("需独立 Reviewer 对固定草案审查")
    if data.get("fingerprint") != fingerprint or any(data.get(k) != "pass" for k in ("specification", "engineering")):
        raise ValueError("设计审查过期或规格、工程尚未双通过")
    strings(data.get("evidence"), "独立审查 evidence")
    return git(root, "rev-parse", f"{revision}:{REVIEW}").decode().strip()


def require(root, revision):
    plan, _, fp = snapshot(root, revision)
    evidence = review(root, revision, plan, fp)
    try:
        approval = json.loads(storage(root).read_text())
    except FileNotFoundError as exc:
        raise ValueError("缺少设计批准，请先执行 devkit design approve") from exc
    if (approval.get("fingerprint"), approval.get("review")) != (fp, evidence):
        raise ValueError("批准的设计输入或独立审核已变化")
    git(root, "merge-base", "--is-ancestor", approval["revision"], revision)
    if approval.get("baseline") is not None:
        recorded = json.loads((brownfield_gate.store(root) / "approval.json").read_text())
        if recorded != approval["baseline"]:
            raise ValueError("行为基线批准与设计批准不匹配")
    return plan, approval


def reconcile(root, revision):
    plan, receipt = require(root, revision)
    actual = inventory(root, revision)
    for path in plan["targets"]:
        if not any(ownership.under(f, path) for f in actual):
            raise ValueError(f"候选尚未实现目标路径：{path}")
    existing = inventory(root, receipt["revision"])
    for path in actual.keys() - existing.keys():
        if not any(ownership.under(path, scope) for scope in [*plan["targets"], *plan["shared"]]):
            raise ValueError(f"候选新增路径偏离已批准布局：{path}")


def ready_path(root, revision):
    return storage(root).parent / "baselines" / (ownership.commit(root, revision) + ".json")


def require_ready(root, revision):
    plan, approval = require(root, revision)
    try:
        receipt = json.loads(ready_path(root, revision).read_text())
    except FileNotFoundError as exc:
        raise ValueError("该提交缺少运行回执，请执行 devkit design verify") from exc
    if receipt != approval:
        raise ValueError("运行基线与当前设计批准不一致")
    return plan
