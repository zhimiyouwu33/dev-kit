"""Plan and verify project template updates and eligible regional fast-forwards."""

import hashlib
import json
import os
from pathlib import Path

from devkit.core import update_regions as regions
from devkit.core import update_source as uv
from devkit.core.brownfield import git
from devkit.core.brownfield_candidate import advance_verified
from devkit.core.codex_user import install_user
from devkit.core.manifest import MANIFEST, project_path
from devkit.core.upgrade_actions import action_summary, navigation_summary
from devkit.runtime import git_assist_lib as lib
from devkit.runtime.brownfield_gate import save


def template(python, worker, mode, root, *args):
    return json.loads(uv.run(python, "-IB", str(worker), mode, str(root), *args))


def public_revision(root):
    result = lib.git("rev-parse", "--verify", "HEAD", cwd=root)
    return result.stdout.strip() if not result.returncode else ""


def adapter_plan(tmp, report, root, apply=False):
    for rel, content in report["generated"].items():
        path = project_path(tmp, rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    return install_user(
        tmp, Path.home(), apply, owner_root=root, existing_only=True, codex_home=os.environ.get("CODEX_HOME")
    )


def plan_project(root, candidate, worker, target, temp):
    data = json.loads(project_path(root, MANIFEST).read_text())
    source = data.get("update_source")
    print(f"项目 {root}，模板 {data.get('template_version', '未知')}，来源 {source or '未知（按实际内容核对）'}")
    plan = candidate.plan(root)
    print(action_summary(plan["counts"]))
    for line in navigation_summary(plan.get("navigation", [])):
        print(line)
    # Legacy candidates may not have path validation. Independently constrain every destination and base.
    for rel in plan["writes"]:
        project_path(root, rel)
    for name, paths in plan["impact"].items():
        if paths:
            print(f"{name}变更 {len(paths)} 项：{'、'.join(paths[:4])}")
    plan["update"] = bool(
        plan["writes"]
        or plan["migrations"]
        or source != target.record()
        or data.get("template_version") != candidate.version
    )
    host = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
    identity = {
        p.name: uv.digest(p)
        for p in [host / "hooks.json", *sorted((host / "agents").glob("devkit-*.toml"))]
        if p.is_file()
    }
    actual = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest() if identity else "未安装"
    print(f"Codex 宿主 {host}，已装适配 {len(identity)} 件，内容 {actual}")
    plan["host"] = adapter_plan(temp, plan, root)
    for line in plan["host"]:
        print(line)
    return plan


def protected(areas):
    return any("状态未知" in a.reasons or "获派在途" in a.reasons or (a.busy and bool(a.witnesses)) for a in areas)


def sync_project(root, candidate, revision, areas, journal):
    actionable = {a.branch for a in areas if a.eligible and a.tip != revision}
    if not actionable:
        return
    regions.require_clean(root, revision)
    if git(root, "symbolic-ref", "--short", "HEAD") != "main":
        raise ValueError("先在 main 确认公共提交")
    # Validate using the candidate's own entry and the fixed checkout. Never synthesize approval.
    try:
        regions.require_verified(root, revision)
    except (ValueError, OSError):
        journal.stage("验证公共基线", revision=revision)
        output = uv.run(candidate.python, "-IB", "-m", "devkit", "design", "verify", "--root", str(root))
        journal.stage("公共基线验证通过", revision=revision, details=output.splitlines())
        regions.require_verified(root, revision)
    for branch in sorted(actionable):
        siblings = [a for a in areas if a.branch == branch]
        if not all(a.eligible for a in siblings):
            continue
        a = siblings[0]
        advance_verified(root, revision, a, siblings)
        journal.stage("区域已快进", branch=branch, previous=a.tip, revision=revision)
        print(f"{branch} 已快进到 {revision}")


def apply_project(root, target, candidate, worker, plan, original, areas, journal, temp, identity):
    current = public_revision(root)
    if (
        current != original
        or regions.require_public_writer(root, original, areas) != identity
        or (original and regions.inventory(root, original) != areas)
    ):
        raise ValueError("总包提交已变化，请重新预览")
    initially_clean = current and not lib.changed_paths(root)
    shared = protected(areas)
    if plan["update"]:
        paths = sorted(set(plan["writes"]) | {MANIFEST})
        if areas and not initially_clean:
            raise ValueError("总包有独立未提交改动。请先处理并提交，再生成可验证的公共更新基线")
        files = journal.backup(root, paths)
        try:
            result = template(candidate.python, worker, "apply", root, plan["digest"])
            journal.stage("模板检查", result=result["details"], manual=result["manual"], checks_ok=result["checks_ok"])
            if result["manual"] or not result["checks_ok"]:
                raise ValueError("模板含人工项或检查失败。核对 .new/.merge 与日志，修复后按固定目标重试")
            for rel, expected in result["expected"].items():
                actual = project_path(root, rel)
                if (uv.digest(actual) if actual.is_file() else None) != expected:
                    raise ValueError(f"升级期间文件内容变化，请核对 {rel}")
            path = project_path(root, MANIFEST)
            data = json.loads(path.read_text())
            data["update_source"] = target.record()
            save(path, data)
        finally:
            journal.after(root, files)
        print(f"总包模板已更新至 {candidate.version} @ {target.pin}")
        print("项目自有 AGENTS.md、区域指引与手册可对照固定版本 init 结果合入；宿主生效范围须在新会话检查。")
        if any(plan["impact"].values()):
            print("项目规范或适配更新后，请在总包及已同步区域新开会话核验；在途工作区仍沿用原基点")
        if areas:
            changed = lib.changed_paths(root)
            if not initially_clean or set(changed) - set(paths):
                raise ValueError("总包含独立改动或人工修复。核对后自行提交，再重试公共基线验证")
            if changed:
                if regions.checkout_identity(root) != identity or regions.inventory(root, original) != areas:
                    raise ValueError("提交前总包已变化")
                git(root, "--literal-pathspecs", "add", "--", *changed)
                expected_tree = git(root, "write-tree")
                if set(lib.changed_paths(root)) - set(paths) or any(
                    (uv.digest(root / rel) if (root / rel).is_file() else None) != files[rel]["after"]
                    for rel in changed
                ):
                    raise ValueError("暂存文件与已检查的模板结果不同，停止提交")
                if regions.checkout_identity(root) != identity or regions.inventory(root, original) != areas:
                    raise ValueError("提交前总包写权、区域引用或在途任务已变化")
                git(
                    root,
                    "--literal-pathspecs",
                    "commit",
                    "--only",
                    "-m",
                    "chore(toolkit): update verified infrastructure",
                    "--",
                    *changed,
                )
                current = public_revision(root)
                journal.stage("公共提交", previous=original, revision=current)
                if (
                    git(root, "rev-parse", current + "^{tree}") != expected_tree
                    or git(root, "rev-parse", current + "^") != original
                ):
                    raise ValueError("公共提交与已验暂存树不同，请人工复核")
                regions.record_infrastructure(root, original, current, changed, target.record())
    if plan["host"] and not shared:
        actions = adapter_plan(temp, plan, root)
        if plan["host"] != actions:
            raise ValueError("宿主配置在预览后变化，请重新预览")
        adapter_plan(temp, plan, root, apply=True)
        journal.stage("宿主", actions=actions)
        if any(s.startswith("更新") for s in actions):
            print("请在该项目新开 Codex 会话，核对规范、技能和助手模型；现有会话可继续工作")
    elif plan["host"] and shared:
        journal.stage("宿主延期", reason="区域仍有任务或未知状态")
    if areas:
        # Baseline may have advanced solely by our checked infrastructure commit. Regional facts must still match.
        fresh = regions.inventory(root, current)
        for before, after in zip(areas, fresh, strict=True):
            if (before.node, before.branch, before.tip, before.features, before.witnesses) != (
                after.node,
                after.branch,
                after.tip,
                after.features,
                after.witnesses,
            ):
                raise ValueError("区域在确认后变化，请重新预览")
        sync_project(root, candidate, current, fresh, journal)
