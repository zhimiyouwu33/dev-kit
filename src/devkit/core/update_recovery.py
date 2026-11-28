"""Confirm and restore a template or installed CLI from its recorded scope."""

import os
from contextlib import ExitStack
from pathlib import Path

from devkit.core import update_install
from devkit.core import update_regions as regions
from devkit.core import update_source as uv
from devkit.core.update_project import protected, public_revision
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
