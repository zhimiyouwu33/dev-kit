"""Orchestrate one pinned install, a three-way template update and verified regional fast-forwards."""

import json
import os
import shutil
import tempfile
from contextlib import ExitStack
from dataclasses import asdict
from importlib.resources import files
from pathlib import Path

from devkit.core import update_install, update_preview
from devkit.core import update_regions as regions
from devkit.core import update_source as uv
from devkit.core.manifest import MANIFEST, project_path
from devkit.core.project import find_root
from devkit.core.update_journal import Receipt, configuration
from devkit.core.update_project import apply_project, plan_project, protected, public_revision, template
from devkit.core.update_source import preference
from devkit.core.upgrade_plan import check_direction
from devkit.runtime import git_assist_lib as lib
from devkit.runtime.brownfield_gate import save
from devkit.runtime.region_lock import directory_lock


def confirm(args):
    return args.yes or (args.apply and input("执行以上计划？[y/N] ").strip().lower() in {"y", "yes"})


def restore(args, root, receipt):
    if (str(root) if root else None) != receipt.data["root"]:
        raise ValueError("恢复时请从原项目或原项目外范围运行")
    identity = regions.checkout_identity(root) if root else None
    receipt.require_checkout(root, identity, template=bool(args.restore_template))
    if args.restore_template:
        if not root:
            raise ValueError("请从日志所列项目运行模板恢复")
        with regions.checkout_lock(root, identity):
            if regions.checkout_identity(root) != identity:
                raise ValueError("恢复前工作区身份已变化")
            receipt.require_checkout(root, identity, template=True)
            receipt.restore(root, False)
            if confirm(args):
                current = regions.checkout_identity(root)
                if current != identity:
                    raise ValueError("确认后恢复工作树、分支或写者变更，请重新核对原日志")
                receipt.require_checkout(root, current, template=True)
                receipt.restore(root, True)
        return 0
    original = uv.Source(**receipt.data["old"]["source"])
    old = original
    if "rollback_source" in receipt.data and (not Path(old.url).is_file() or uv.digest(Path(old.url)) != old.pin):
        old = uv.Source(**receipt.data["rollback_source"])
    try:
        current = update_install.installed()
    except (OSError, ValueError, KeyError):
        current = None
    if (
        current
        and (original.matches_install(current.source) or old.matches_install(current.source))
        and (current.payload == receipt.data["old"]["payload"])
    ):
        print("旧 CLI 已就位")
        return 0
    tools = update_install.recovery_slot(receipt.data)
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
                locks.enter_context(regions.checkout_lock(root, identity))
                current_identity = regions.checkout_identity(root)
                if identity != current_identity:
                    raise ValueError("确认后工作区或写者已变化，请重新预览恢复")
                receipt.require_checkout(root, current_identity)
                if public_revision(root) != base or (base and regions.inventory(root, base) != observed):
                    raise ValueError("确认后派发或总包已变化，请重新预览恢复")
            update_install.recovery_slot(receipt.data)
            if current and current != update_install.installed():
                raise ValueError("恢复前 CLI 已变化")
            result = update_install.install(old, os.environ.copy())
            if result.payload != receipt.data["old"]["payload"]:
                raise ValueError("恢复的程序内容与原始记录不匹配")
            receipt.stage("已恢复CLI", installed=result.record())
    return 0


def execute(args):
    if sum(bool(x) for x in (args.resume, args.restore_cli, args.restore_template)) > 1:
        raise ValueError("一次选择一个重试或恢复操作")
    start = args.root or Path.cwd()
    if args.restore_cli or args.restore_template:
        receipt = Receipt.load(args.restore_cli or args.restore_template)
        if receipt.data.get("scope") == "local-template":
            if not args.restore_template:
                raise ValueError("局部模板回执只能用于 --restore-template")
            root = find_root(start)
        else:
            root = regions.project(start)
        return restore(args, root, receipt)
    root = regions.project(start)
    config = configuration()
    saved = json.loads(config.read_text()) if config.is_file() else {}
    retry = Receipt.load(args.resume) if args.resume else None
    if retry and retry.data.get("scope") == "local-template":
        raise ValueError("局部更新请重新运行项目专用 CLI 的 upgrade，恢复请用 --restore-template")
    identity = regions.checkout_identity(root) if root else None
    if retry:
        if (str(root) if root else None) != retry.data["root"]:
            raise ValueError("重试项目与固定日志不符，请从原项目执行")
        retry.require_checkout(root, identity)
    choice, target = preference(args, saved, retry)
    current = update_install.installed()
    target.verify_build()
    change_cli = not target.matches_install(current.source)
    print(f"实际 CLI {current.entry} {current.version} {current.source.kind} {current.source.pin}")
    print(f"目标 {choice['channel']} {choice.get('ref', '')} {target.url} @ {target.pin}")
    if target.kind == "wheel":
        print(f"制品 SHA-256 {target.pin}，已核对的包源码提交 {target.commit or '未知'}")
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
        authorized = False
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
            if root:
                check_direction(json.loads(project_path(root, MANIFEST).read_text()), candidate.version)
                if regions.require_public_writer(root, original, areas) != identity:
                    raise ValueError("公共基线在预览时变化，请重新执行")
            if target.kind == "wheel" and (args.apply or args.yes) and not target.commit:
                raise ValueError("安装 wheel 需要 --commit 和对应 Git 来源，以核对制品内容与源码")
            keep = None
            if busy and change_cli and old_entry and Path(old_entry).resolve() != Path(current.entry).resolve():
                try:
                    keep = update_install.retained(old_entry, current)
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
            with ExitStack() as stack:
                stack.enter_context(directory_lock(Path(current.python).parent.parent.parent))
                if root:
                    stack.enter_context(regions.checkout_lock(root, identity))
                if (
                    update_install.installed() != current
                    or (json.loads(config.read_text()) if config.is_file() else {}) != saved
                ):
                    raise ValueError("计划后 CLI 或来源配置变化，请重新预览")
                if root and (
                    (original and areas != regions.inventory(root, original)) or public_revision(root) != original
                ):
                    raise ValueError("计划后总包或区域状态变化，请重新预览")
                if root:
                    check_direction(json.loads(project_path(root, MANIFEST).read_text()), candidate.version)
                    if retry:
                        retry.require_checkout(root, regions.checkout_identity(root))
                    if regions.require_public_writer(root, original, areas) != identity:
                        raise ValueError("确认后总包或写者身份已变化")
                authorized = True
                journal = journal or Receipt.create(
                    root=str(root) if root else None,
                    old=current.record(),
                    choice=choice,
                    target=target.record(),
                    revision=original,
                    checkout=identity,
                )
                journal.stage("确认", regions=[asdict(a) for a in areas])
                staged = update_install.install(target, update_install.staging_env(tmp)) if change_cli else current
                if staged.version != candidate.version or staged.payload != candidate.payload:
                    raise ValueError("构建结果与静态预览的固定包文件不一致，请检查构建后再重试")
                candidate = staged
                if plan:
                    real = template(candidate.python, worker, "plan", root)
                    if plan["digest"] != real["digest"] or plan["writes"] != real["writes"]:
                        raise ValueError("候选生成器与可信静态预览的写入计划不同，延期项目升级，请核对版本兼容")
                if root and (
                    regions.require_public_writer(root, original, areas) != identity
                    or (original and regions.inventory(root, original) != areas)
                ):
                    raise ValueError("核验候选后总包、写者或区域发生变化，请重新预览")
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
                    apply_project(
                        root, target, candidate, worker, plan, original, areas, journal, tmp / "host", identity
                    )
                if change_cli and not blocked_cli:
                    if keep:
                        if update_install.retained(old_entry, current) != keep:
                            raise ValueError("保留的旧程序在确认后变化")
                        journal.data["retained"] = keep.entry
                        journal.stage("旧任务程序", installed=keep.record())
                    journal.preserve_controller()
                    slot = Path(current.python).parent.parent.stat()
                    journal.stage("安装CLI", slot=[slot.st_dev, slot.st_ino])
                    installed = update_install.install(target, os.environ.copy())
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
                    checkout=identity,
                )
            if journal and authorized:
                journal.stage("失败", error=str(exc))
                print(f"修复后运行 devkit update --resume {journal.path} --apply")
            raise
