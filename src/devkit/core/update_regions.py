"""Reconcile the fixed main tree with actual regional refs, worktrees and dispatch evidence."""

import json
import shlex
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from devkit.core.brownfield import git, pin, require_clean
from devkit.runtime import brownfield_gate, design_gate, dispatch_context, ownership, treelib
from devkit.runtime import git_assist_lib as lib
from devkit.runtime.region_lock import directory_lock, region_lock
from devkit.runtime.ticket_lanes import accepted as _accepted


def project(start):
    start = start.resolve()
    top = lib.git("rev-parse", "--show-toplevel", cwd=start)
    if top.returncode == 0:
        wt = Path(top.stdout.strip())
        trees = lib.worktrees(wt)
        if "main" in trees and (trees["main"] / ".devkit/manifest.json").is_file():
            return trees["main"]
        if (wt / ".devkit/manifest.json").is_file():
            if any(path != wt for path, _ in _worktrees(wt)) or lib.git(
                "symbolic-ref", "--short", "HEAD", cwd=wt
            ).stdout.startswith(("feat/", "integ/", "change/")):
                raise ValueError(local_hint(wt))
            return wt
    return next((p for p in (start, *start.parents) if (p / ".devkit/manifest.json").is_file()), None)


def local_hint(root):
    return (
        f"无法确定项目 main 总包工作树或公共写权。若仅获准更新本工作区，"
        f"请用已核对的项目专用 CLI 执行 upgrade --root {shlex.quote(str(root))} --dry-run"
    )


def checkout_identity(root):
    identity = {"directory": dispatch_context.directory_identity(root)}
    if not identity["directory"]:
        raise ValueError("项目目录身份未知")
    top = lib.git("rev-parse", "--show-toplevel", cwd=root)
    if top.returncode:
        if (root / ".git").exists() or (root / ".git").is_symlink():
            raise ValueError("无法核实 Git 工作树身份")
        return identity
    git_dir = Path(git(root, "rev-parse", "--absolute-git-dir"))
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    identity.update(
        gitdir=dispatch_context.directory_identity(git_dir),
        common=dispatch_context.directory_identity(common),
        worktree=top.stdout.strip(),
        branch=lib.git("symbolic-ref", "--quiet", "HEAD", cwd=root).stdout.strip(),
        revision=lib.git("rev-parse", "--verify", "HEAD", cwd=root).stdout.strip(),
        dispatch=dispatch_context.current(root),
        integration=lib.git(
            "rev-parse", "--verify", "--quiet", dispatch_context.INTEGRATION_REF, cwd=root
        ).stdout.strip(),
    )
    if not identity["gitdir"] or not identity["common"]:
        raise ValueError("Git 工作树或共享仓库目录身份未知")
    return identity


def checkout_lock(root, identity):
    return region_lock(root) if "gitdir" in identity else directory_lock(root)


def require_local_writer(identity):
    if identity.get("dispatch") or identity.get("integration"):
        raise ValueError("该工作树有派发或集成写者，须沿原票固定版本续作；请在获准的独立工作树更新")


def require_public_writer(root, revision, areas):
    identity = checkout_identity(root)
    require_local_writer(identity)
    if areas:
        if identity.get("branch") != "refs/heads/main" or identity.get("worktree") != str(root):
            raise ValueError(local_hint(root))
        require_clean(root, revision)
        # A live/registered region relies on a previously approved, verified shared baseline.
        if any(area.tip or area.features or area.node == "未登记" for area in areas):
            require_verified(root, revision)
    return identity


@dataclass
class Area:
    node: str
    branch: str
    tip: str
    features: dict = field(default_factory=dict)
    reasons: list = field(default_factory=list)
    manifest: str = "未知"
    witnesses: list = field(default_factory=list)

    @property
    def busy(self):
        return any(reason in self.reasons for reason in ("获派在途", "状态未知", "未提交", "未合并"))

    @property
    def eligible(self):
        return self.reasons == ["已完成可同步"]


def _worktrees(root):
    raw = git(root, "worktree", "list", "--porcelain", "-z")
    for record in raw.split("\0\0"):
        lines = record.strip("\0").split("\0")
        if lines[0].startswith("worktree "):
            name = next((s.removeprefix("branch refs/heads/") for s in lines if s.startswith("branch refs/heads/")), "")
            yield Path(lines[0][9:]), name


def inventory(root, base):
    tree = lib.git("show", f"{base}:{design_gate.TREE}", cwd=root)
    nodes, status = treelib.parse_tree_text(tree.stdout)
    registered = [
        n.id
        for n in nodes
        if not any(c.id.startswith(n.id + "/") for c in nodes) and n.type != "集成" and not n.all_deps
    ]
    refs = dict(
        line.split(" ", 1)
        for line in git(root, "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads").splitlines()
    )
    wts = list(_worktrees(root))
    unknown = []
    known_features = set()
    areas = []
    for node in registered:
        branch = ownership.region(root, node, base)
        tip = refs.get(branch, "")
        area = Area(node, branch, tip)
        prefix = "change/" + node.replace("/", "-") + "/"
        feat = lib.feat_branch(node)
        area.features = {k: v for k, v in refs.items() if k == feat or k.startswith(prefix)}
        known_features.update(area.features)
        if tip:
            m = lib.git("rev-parse", "--verify", f"{tip}:.devkit/manifest.json", cwd=root)
            area.manifest = m.stdout.strip() or "未知"
            if not lib.is_ancestor(tip, base, root):
                area.reasons.append("未合并")
            if area.manifest == "未知":
                area.reasons.append("状态未知")
        for feature, revision in area.features.items():
            if not lib.is_ancestor(revision, base, root):
                area.reasons.append("未合并")
            checked = next((w for w, b in wts if b == feature and w.is_dir()), None)
            pointer = dispatch_context.current(checked) if checked else None
            accepted = _accepted(root, base, node, revision, feature, pointer)
            if not accepted:
                area.reasons.append("获派在途" if any(b == feature for _, b in wts) else "状态未知")
        for wt, name in wts:
            if name != branch and name not in area.features:
                continue
            if not wt.is_dir():
                area.reasons.append("状态未知")
                continue
            try:
                dirty = lib.changed_paths(wt)
                pointer = dispatch_context.current(wt)
            except (ValueError, OSError, subprocess.SubprocessError):
                area.reasons.append("状态未知")
                continue
            area.witnesses.append((str(wt), name, pointer, dirty))
            if name == branch:
                area.reasons.append("状态未知")
            if dirty:
                area.reasons.append("未提交")
            if pointer:
                try:
                    obj = json.loads(git(wt, "cat-file", "blob", pointer))
                    valid = obj["node"] == node and lib.is_ancestor(obj["base"], pin(wt, "HEAD"), wt)
                except (ValueError, KeyError, TypeError):
                    valid = False
                if not valid:
                    area.reasons.append("状态未知")
                elif (obj["base"] == pin(wt, "HEAD") and not name.startswith("change/")) or not _accepted(
                    root, base, node, pin(wt, "HEAD"), name, pointer
                ):
                    area.reasons.append("获派在途")
        if not tip:
            area.reasons.append("状态未知" if area.features else "未派发")
        if status != "已确认":
            area.reasons.append("状态未知")
        areas.append(area)
    known = {"main", *(a.branch for a in areas), *known_features}
    for wt, name in wts:
        if wt != root and name not in known:
            if not name and wt.is_dir():
                sha = pin(wt, "HEAD")
                receipt = brownfield_gate.store(root) / "candidates" / (sha + ".json")
                if receipt.is_file() and not lib.changed_paths(wt) and not dispatch_context.current(wt):
                    record = json.loads(receipt.read_text())
                    if record.get("revision") == sha and isinstance(record.get("passed"), bool):
                        continue
            unknown.append(name or str(wt))
    unknown.extend(k for k in refs if k.startswith(("integ/", "change/", "feat/")) and k not in known)
    if unknown:
        areas.append(Area("未登记", "、".join(sorted(set(unknown))), "", reasons=["状态未知"]))
        for a in areas:
            if a.tip:
                a.reasons.append("状态未知")
    for a in areas:
        a.reasons = list(dict.fromkeys(a.reasons)) or ["已完成可同步"]
    return areas


def bound_program(areas):
    """Only an independently invocable entry already bound by every open dispatch is evidence."""
    entries = set()
    for area in areas:
        if not area.busy:
            continue
        if "状态未知" in area.reasons or not area.witnesses:
            return None
        for wt, branch, pointer, _ in area.witnesses:
            if branch not in area.features or not pointer:
                return None
            item = json.loads(git(Path(wt), "cat-file", "blob", pointer))
            program = item.get("program")
            if not isinstance(program, dict) or not isinstance(program.get("entry"), str):
                return None
            entry = Path(program["entry"])
            if not entry.is_absolute() or (program.get("resolved") and str(entry.resolve()) != program["resolved"]):
                return None
            entries.add(program["entry"])
    return entries.pop() if len(entries) == 1 else None


def infra_record(root, revision):
    return brownfield_gate.store(root).parent / "update" / (revision + ".json")


def change_objects(root, before, after):
    rows = git(
        root,
        "diff-tree",
        "--no-commit-id",
        "--no-renames",
        "--raw",
        f"--abbrev={len(after)}",
        "-r",
        "-z",
        before,
        after,
    )
    pairs = iter(rows.rstrip("\0").split("\0")) if rows else iter(())
    return {path: header for header, path in zip(pairs, pairs, strict=True)}


def record_infrastructure(root, before, revision, paths, target):
    objects = change_objects(root, before, revision)
    if set(objects) != set(paths) or git(root, "rev-parse", revision + "^") != before:
        raise ValueError("新提交包含未经模板计划确认的路径，停止区域同步")
    brownfield_gate.save(
        infra_record(root, revision), {"before": before, "revision": revision, "objects": objects, "source": target}
    )


def proves_infrastructure(root, previous, base):
    cursor = base
    while cursor != previous:
        path = infra_record(root, cursor)
        if not path.exists():
            return False
        record = json.loads(path.read_text())
        parent = git(root, "rev-parse", cursor + "^")
        source = json.loads(git(root, "show", cursor + ":.devkit/manifest.json")).get("update_source")
        if (
            (record.get("before"), record.get("revision"), record.get("objects"), record.get("source"))
            != (parent, cursor, change_objects(root, parent, cursor), source)
            or not source
            or not lib.is_ancestor(previous, parent, root)
        ):
            return False
        cursor = parent
    return True


def require_verified(root, base):
    require_clean(root, base)
    if git(root, "symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("请在 main 总包工作树验证公共基线")
    design_gate.require_ready(root, base)
    if ownership.load(root, base) is not None:
        problem = brownfield_gate.check_baseline(root, base)
        if problem:
            raise ValueError(problem)
