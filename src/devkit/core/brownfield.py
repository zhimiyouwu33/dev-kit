"""从本地 Git 来源保全可达历史；调查、批准与运行证据分别记录。"""

import json
import os
import platform
import subprocess
import sys
from pathlib import Path

from devkit.runtime import brownfield_gate as gate
from devkit.runtime import run_tests

BLUEPRINT = "docs/architecture/00-overview.md"


def git(root, *args):
    p = subprocess.run(["git", "--no-optional-locks", *args], cwd=root, capture_output=True, text=True)
    if p.returncode:
        raise ValueError(f"git {args[0]} 失败（退出 {p.returncode}），请检查引用及工作目录")
    return p.stdout.rstrip("\n")


def pin(root, ref):
    return git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


def snapshot(source):
    return {
        "refs": git(source, "for-each-ref", "--format=%(objectname) %(refname)").splitlines(),
        "worktrees": git(source, "worktree", "list", "--porcelain").splitlines(),
        "status": git(source, "status", "--porcelain=v1", "-z", "--untracked-files=all").split("\0")[:-1],
    }


def start(source, dest, revision):
    source, dest = source.resolve(), dest.resolve()
    if not source.is_dir() or Path(git(source, "rev-parse", "--show-toplevel")).resolve() != source:
        raise ValueError("请指定已有 Git 工作树根目录；无 Git 项目先保全文件快照")
    if dest.is_relative_to(source) or source.is_relative_to(dest):
        raise ValueError("接管目录必须与原工作树分离")
    sha = pin(source, revision)
    before = snapshot(source)
    dest.mkdir(mode=0o700)
    bundle = dest / "source.bundle"
    gate.save(dest / "inventory.json", {"source_revision": sha, **before, "working_files": "listed-only"})
    git(source, "bundle", "create", str(bundle), "--all", "HEAD")
    git(source, "bundle", "verify", str(bundle))
    git(dest, "-c", "init.defaultBranch=main", "clone", "--no-checkout", "--", str(bundle), "project")
    target = dest / "project"
    git(target, "-c", "core.hooksPath=/dev/null", "checkout", "--detach", sha)
    # A detached chosen baseline may differ from the bundle's default branch.
    git(target, "branch", "-f", "main", sha)
    git(target, "switch", "main")
    if snapshot(source) != before or pin(source, revision) != sha:
        raise ValueError("原仓在取证时变化；保留候选重新核查，不得用于批准")
    gate.save(gate.store(target) / "source.json", {"revision": sha, "bundle": str(bundle)})
    print(f"接管工作目录 {target}\n固定基线 {sha}\n工作区改动仅登记，尚未导入。调查入口 {dest / 'inventory.json'}")


def source_path(root, revision, path):
    p = Path(path)
    if p.is_absolute() or not p.parts or any(x in {".git", ".."} for x in p.parts) or p.as_posix() != path:
        raise ValueError("请使用规范的仓库相对路径")
    return git(root, "rev-parse", "--verify", f"{revision}:{path}")


def require_clean(root, revision):
    if git(root, "status", "--porcelain") or pin(root, "HEAD") != revision:
        raise ValueError("工作树或受验提交已变化")


def approve(root, blueprint, scope, decision):
    revision = pin(root, "HEAD")
    require_clean(root, revision)
    if not (root / scope).resolve().is_relative_to(root) or not (root / blueprint).resolve().is_relative_to(root):
        raise ValueError("受验文件必须位于接管仓库内")
    if not decision.strip():
        raise ValueError("需要负责人的批准记录")
    from devkit.runtime import design_gate

    if design_gate.recovery_requirements.was_enabled(root, revision):
        design_gate.snapshot(root, revision)
    record = {
        "revision": revision,
        "blueprint": source_path(root, revision, blueprint),
        "path": blueprint,
        "scope": scope,
        "decision": decision,
        "journey": source_path(root, revision, scope),
        "ownership": source_path(root, revision, "docs/architecture/ownership.toml"),
    }
    gate.save(gate.store(root) / "approval.json", record)
    print(f"已登记批准的设计和测试范围 {revision} {scope}")


def run_approved_journey(root, revision, approval, restored_ownership=None):
    """复跑批准的原旅程。回退仅可使用计划算出的完整映射，父提交仍须匹配原批准。"""
    require_clean(root, revision)
    scope = approval["scope"]
    git(root, "merge-base", "--is-ancestor", approval["revision"], revision)
    mapping = "docs/architecture/ownership.toml"
    approved_at = revision if restored_ownership is None else pin(root, revision + "^")
    if approval["blueprint"] != source_path(root, revision, approval["path"]) or approval["ownership"] != source_path(
        root, approved_at, mapping
    ):
        raise ValueError("蓝图或责任映射已变化，需要新的批准")
    if restored_ownership is not None:
        expected = subprocess.check_output(
            ["git", "hash-object", "--stdin"], cwd=root, input=restored_ownership.encode()
        )
        if expected.decode().strip() != source_path(root, revision, mapping):
            raise ValueError("恢复后的责任映射与回退计划不符")
    if source_path(root, revision, scope) != approval["journey"]:
        raise ValueError("已批准的验收用例已变化，请核对后重新批准")
    result = run_tests.run(root, [scope], case_scope=scope)
    counts = result.counts or {}
    require_clean(root, revision)
    if approval != json.loads((gate.store(root) / "approval.json").read_text()):
        raise ValueError("验收过程中批准记录已变化，请重新核对")
    if result.code or not counts.get("passed") or counts.get("errors") or counts.get("failures"):
        raise ValueError("关键旅程须实际运行且通过\n" + "\n".join(result.lines))
    return counts["passed"], result.lines


def verify(root):
    revision = pin(root, "HEAD")
    require_clean(root, revision)
    path = gate.receipt(root, revision)
    approval = json.loads((gate.store(root) / "approval.json").read_text())
    path.unlink(missing_ok=True)
    from devkit.runtime import design_gate

    if design_gate.storage(root).exists() or design_gate.recovery_requirements.was_enabled(root, revision):
        plan, _ = design_gate.require(root, revision)
        for check in plan.get("boundary_tests", []):
            result = run_tests.run(root, [check], case_scope=check)
            print("\n".join(result.lines))
            if result.code or not (result.counts or {}).get("passed"):
                raise ValueError(f"项目源码边界检查未通过：{check}")
    passed, lines = run_approved_journey(root, revision, approval)
    print("\n".join(lines))
    gate.save(
        path,
        {
            **approval,
            "revision": revision,
            "state": "passed",
            "approval_revision": approval["revision"],
            "passed": passed,
            "checks": lines,
            "environment": [platform.system(), sys.version.split()[0], os.name],
        },
    )
    print(path)


def status(root):
    head = pin(root, "HEAD")
    records = gate.store(root)
    print(f"当前版本 {head}\n蓝图 {BLUEPRINT}\n本机证据目录 {records}")
    for name in ("source.json", "approval.json"):
        path = records / name
        if path.exists():
            print(name, json.loads(path.read_text())["revision"])
    print(gate.check_baseline(root, head) or "该提交已通过存量基线")


def refresh(root, ledger):
    records = json.loads(ledger.read_text())
    revision = pin(root, "HEAD")
    for item in records:
        anchor = pin(root, item["revision"])
        blobs = item["inputs"]
        if not blobs:
            raise ValueError("声明缺少固定输入")
        if any(source_path(root, anchor, path) != blob for path, blob in blobs.items()):
            raise ValueError("原始依据与固定提交不符")
        try:
            same = all(source_path(root, revision, path) == blob for path, blob in blobs.items())
        except ValueError:
            same = False
        print(item["id"], "可复用" if same else "需复核")
