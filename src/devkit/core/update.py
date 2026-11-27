"""Orchestrate one pinned install, a three-way template update and verified regional fast-forwards."""

import hashlib
import json
import os
import shutil
import tempfile
from contextlib import ExitStack
from dataclasses import asdict
from importlib.resources import files
from pathlib import Path

from devkit.core import update_preview
from devkit.core import update_regions as regions
from devkit.core import update_source as uv
from devkit.core.brownfield import git
from devkit.core.brownfield_candidate import advance_verified
from devkit.core.codex_user import install_user
from devkit.core.manifest import MANIFEST, project_path
from devkit.core.update_journal import Receipt, configuration
from devkit.runtime import git_assist_lib as lib
from devkit.runtime.brownfield_gate import save
from devkit.runtime.region_lock import directory_lock, region_lock


def confirm(args):
    return args.yes or (args.apply and input("执行以上计划？[y/N] ").strip().lower() in {"y", "yes"})


def preference(args, saved, retry):
    fields = (args.git_url, args.commit, args.wheel, args.sha256)
    requested_ref = args.experimental_ref
    if retry:
        if args.channel or requested_ref or any(fields):
            raise ValueError("重试自动沿用日志固定目标，请移除来源选项")
        return retry.data["choice"], uv.Source(**retry.data["target"])
    channel = args.channel or saved.get("channel")
    if not channel:
        raise ValueError("首次请明确选择 --channel stable、experimental 或 fixed")
    if requested_ref and args.channel != "experimental":
        raise ValueError("指定或切换实验线路需要明确提供 --channel experimental")
    if channel == "fixed" and not any(fields) and saved.get("channel") == channel:
        return saved, uv.Source(**saved["source"])
    if not args.channel and "url" in saved and saved["url"] != uv.OFFICIAL:
        raise ValueError("保存的官方仓与当前程序不同，请明确核对并选择来源")
    ref = None
    if channel == "experimental":
        ref = requested_ref or (saved.get("ref") if saved.get("channel") == channel else None) or uv.EXPERIMENTAL
    target = uv.select(channel, *fields, experimental_ref=ref)
    choice = {"channel": channel}
    if channel != "fixed":
        choice["url"] = uv.OFFICIAL
    if channel == "experimental":
        choice["ref"] = ref
    if channel == "fixed":
        choice["source"] = target.record()
    return choice, target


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


def apply_project(root, target, candidate, worker, plan, original, areas, journal, temp):
    current = public_revision(root)
    if current != original:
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
        if any(plan["impact"].values()):
            print("项目规范或适配更新后，请在总包及已同步区域新开会话核验；在途工作区仍沿用原基点")
        if areas:
            changed = lib.changed_paths(root)
            if not initially_clean or set(changed) - set(paths):
                raise ValueError("总包含独立改动或人工修复。核对后自行提交，再重试公共基线验证")
            if changed:
                if public_revision(root) != current:
                    raise ValueError("提交前总包已变化")
                git(root, "--literal-pathspecs", "add", "--", *changed)
                expected_tree = git(root, "write-tree")
                if set(lib.changed_paths(root)) - set(paths) or any(
                    (uv.digest(root / rel) if (root / rel).is_file() else None) != files[rel]["after"]
                    for rel in changed
                ):
                    raise ValueError("暂存文件与已检查的模板结果不同，停止提交")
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


def restore(args, root):
    receipt = Receipt.load(args.restore_cli or args.restore_template)
    if (str(root) if root else None) != receipt.data["root"]:
        raise ValueError("恢复时请从原项目或原项目外范围运行")
    if args.restore_template:
        if not root:
            raise ValueError("请从日志所列项目运行模板恢复")
        with region_lock(root) if (root / ".git").exists() else directory_lock(root):
            receipt.restore(root, False)
            if confirm(args):
                receipt.restore(root, True)
        return 0
    original = uv.Source(**receipt.data["old"]["source"])
    old = original
    if "rollback_source" in receipt.data and (not Path(old.url).is_file() or uv.digest(Path(old.url)) != old.pin):
        old = uv.Source(**receipt.data["rollback_source"])
    try:
        current = uv.installed()
    except (OSError, ValueError, KeyError):
        current = None
    if (
        current
        and (original.matches_install(current.source) or old.matches_install(current.source))
        and (current.payload == receipt.data["old"]["payload"])
    ):
        print("旧 CLI 已就位")
        return 0
    tools = uv.recovery_slot(receipt.data)
    if current and not uv.Source(**receipt.data["target"]).matches_install(current.source):
        raise ValueError("当前 CLI 已变更，请核对本次安装和恢复日志")
    base = public_revision(root) if root else ""
    observed = regions.inventory(root, base) if base else []
    if protected(observed):
        raise ValueError("存在在途或状态未知的任务，旧程序兼容未经验证，延期共享 CLI 回退")
    print(f"恢复 CLI {old.kind} {old.pin}")
    if confirm(args):
        with ExitStack() as locks:
            locks.enter_context(directory_lock(tools))
            if root:
                locks.enter_context(region_lock(root) if (root / ".git").exists() else directory_lock(root))
                if public_revision(root) != base or (base and regions.inventory(root, base) != observed):
                    raise ValueError("确认后派发或总包已变化，请重新预览恢复")
            uv.recovery_slot(receipt.data)
            if current and current != uv.installed():
                raise ValueError("恢复前 CLI 已变化")
            result = uv.install(old, os.environ.copy())
            if result.payload != receipt.data["old"]["payload"]:
                raise ValueError("恢复的程序内容与原始记录不匹配")
            receipt.stage("已恢复CLI", installed=result.record())
    return 0


def execute(args):
    if sum(bool(x) for x in (args.resume, args.restore_cli, args.restore_template)) > 1:
        raise ValueError("一次选择一个重试或恢复操作")
    root = regions.project(args.root or Path.cwd())
    if args.restore_cli or args.restore_template:
        return restore(args, root)
    config = configuration()
    saved = json.loads(config.read_text()) if config.is_file() else {}
    retry = Receipt.load(args.resume) if args.resume else None
    choice, target = preference(args, saved, retry)
    if retry and (str(root) if root else None) != retry.data["root"]:
        raise ValueError("重试项目与固定日志不符，请从原项目执行")
    current = uv.installed()
    target.verify_build()
    change_cli = not target.matches_install(current.source)
    print(f"实际 CLI {current.entry} {current.version} {current.source.kind} {current.source.pin}")
    print(f"目标 {choice['channel']} {choice.get('ref', '')} {target.url} @ {target.pin}")
    if target.kind == "wheel":
        print(f"制品 SHA-256 {target.pin}，已核对的包源码提交 {target.commit or '未知'}")
        if (args.apply or args.yes) and not target.commit:
            raise ValueError("安装 wheel 需要 --commit 和对应 Git 来源，以核对制品内容与源码")
    original = public_revision(root) if root else ""
    areas = regions.inventory(root, original) if original else []
    for area in areas:
        print(f"{area.node} {area.branch} {area.tip or '—'} {'、'.join(area.reasons)}，清单 {area.manifest}")
    busy = protected(areas)
    bound = regions.bound_program(areas)
    supplied = args.old_cli or (retry and retry.data.get("retained"))
    old_entry = bound if not supplied or str(supplied) == bound else None
    if supplied and not old_entry:
        print("现有派发回执没有绑定该旧程序，共享 CLI 将按实际兼容性判断")
    with tempfile.TemporaryDirectory(prefix="devkit-update-") as folder:
        tmp = Path(folder)
        worker = tmp / "upgrade_worker.py"
        worker.write_bytes(files("devkit.core").joinpath("upgrade_worker.py").read_bytes())
        journal = retry
        authorized = args.yes
        try:
            candidate = (
                update_preview.package(target, tmp / "static")
                if change_cli
                else update_preview.Package(
                    next(Path(current.python).parent.parent.glob("lib/python*/site-packages/devkit")),
                    current.version,
                    current.payload,
                )
            )
            print(f"已核目标程序 {candidate.version}，包内容 SHA-256 {candidate.payload}")
            keep = None
            if busy and change_cli and old_entry and Path(old_entry).resolve() != Path(current.entry).resolve():
                try:
                    keep = uv.retained(old_entry, current)
                except (OSError, ValueError, KeyError) as exc:
                    print(f"原派发程序未核实：{exc}")
            blocked_cli = busy and candidate.payload != current.payload and keep is None
            if blocked_cli:
                print("共享 CLI 延期：现有任务仍可能从 PATH 使用旧程序，本次继续更新总包与合格区域")
            if keep:
                print(f"在途任务保留 {keep.entry}（{keep.version} @ {keep.source.pin}），按此绝对入口续作")
            plan = plan_project(root, candidate, worker, target, tmp / "host") if root else None
            if plan and retry:
                stages = [s["stage"] for s in retry.data["stages"]]
                if areas and "模板备份" in stages and "公共提交" not in stages and lib.changed_paths(root):
                    raise ValueError("日志中的公共提交尚未完成。请先恢复模板，或单独接回经过审核的公共提交后重试")
                checks = [s for s in retry.data["stages"] if s["stage"] == "模板检查"]
                if checks and (not checks[-1]["checks_ok"] or checks[-1]["manual"]):
                    plan["update"] = True
            host_change = plan and any(s.startswith("更新") for s in plan["host"]) and not busy
            pending = (
                (change_cli and not blocked_cli)
                or choice != saved
                or (plan and (plan["update"] or host_change))
                or any(a.eligible and a.tip != original for a in areas)
            )
            if not pending:
                print("无可执行变更" if busy else "已是目标版本，无变化")
                return 0
            if choice != saved:
                print(f"确认后保存来源 {choice['channel']}")
            if not confirm(args):
                print("以上为预览。用 --apply 预览并确认，或用 --yes 执行")
                return 0
            authorized = True
            with ExitStack() as stack:
                stack.enter_context(directory_lock(Path(current.python).parent.parent.parent))
                if root:
                    stack.enter_context(region_lock(root) if (root / ".git").exists() else directory_lock(root))
                if uv.installed() != current or (json.loads(config.read_text()) if config.is_file() else {}) != saved:
                    raise ValueError("计划后 CLI 或来源配置变化，请重新预览")
                if root and (
                    (original and areas != regions.inventory(root, original)) or public_revision(root) != original
                ):
                    raise ValueError("计划后总包或区域状态变化，请重新预览")
                journal = journal or Receipt.create(
                    root=str(root) if root else None,
                    old=current.record(),
                    choice=choice,
                    target=target.record(),
                    revision=original,
                )
                journal.stage("确认", regions=[asdict(a) for a in areas])
                staged = uv.install(target, uv.staging_env(tmp)) if change_cli else current
                if staged.version != candidate.version or staged.payload != candidate.payload:
                    raise ValueError("构建结果与静态预览的固定包文件不一致，请检查构建后再重试")
                candidate = staged
                if plan:
                    real = template(candidate.python, worker, "plan", root)
                    if plan["digest"] != real["digest"] or plan["writes"] != real["writes"]:
                        raise ValueError("候选生成器与可信静态预览的写入计划不同，延期项目升级，请核对版本兼容")
                if choice != saved:
                    journal.stage("来源配置备份", previous=saved)
                    save(config, choice)
                if current.source.kind == "wheel" and change_cli and "rollback_source" not in journal.data:
                    old_wheel = Path(current.source.url)
                    backup_dir = journal.path.parent / "cli"
                    backup_dir.mkdir(exist_ok=True)
                    backup = backup_dir / old_wheel.name
                    shutil.copy2(old_wheel, backup)
                    rollback = uv.Source("wheel", str(backup), current.source.pin)
                    rollback.spec()
                    journal.data["rollback_source"] = asdict(rollback)
                    journal.stage("旧CLI备份", path=str(backup), sha256=rollback.pin)
                if root:
                    apply_project(root, target, candidate, worker, plan, original, areas, journal, tmp / "host")
                if change_cli and not blocked_cli:
                    if keep:
                        if uv.retained(old_entry, current) != keep:
                            raise ValueError("保留的旧程序在确认后变化")
                        journal.data["retained"] = keep.entry
                        journal.stage("旧任务程序", installed=keep.record())
                    journal.preserve_controller()
                    slot = Path(current.python).parent.parent.stat()
                    journal.stage("安装CLI", slot=[slot.st_dev, slot.st_ino])
                    installed = uv.install(target, os.environ.copy())
                    if installed.payload != candidate.payload or installed.version != candidate.version:
                        journal.stage("安装内容不一致", planned=candidate.record(), actual=installed.record())
                        raise ValueError("最终 PATH 程序内容与本次验证的候选不同，请按日志恢复旧 CLI")
                    candidate = installed
                    journal.stage("已核验CLI", installed=candidate.record())
                    print(f"新 PATH 进程 {candidate.entry}，版本 {candidate.version}，来源 {target.pin}")
                elif change_cli:
                    journal.stage("CLI延期", reason="未验证在途任务可切换共享程序")
                journal.stage("完成")
                return 0
        except Exception as exc:
            if not journal and authorized:
                journal = Receipt.create(
                    root=str(root) if root else None,
                    old=current.record(),
                    choice=choice,
                    target=target.record(),
                    revision=original,
                )
            if journal and authorized:
                journal.stage("失败", error=str(exc))
                print(f"修复后运行 devkit update --resume {journal.path} --apply")
            raise
