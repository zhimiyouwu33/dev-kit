"""Install the daily entry and maintain its account-owned, per-worktree bindings."""

import ast
import json
import os
import shlex
import shutil
import sys
from pathlib import Path

from devkit.core import project_program, update_regions
from devkit.core.manifest import MANIFEST, project_path
from devkit.core.update_source import digest, run
from devkit.core.upgrade_plan import effective_version
from devkit.runtime import atomic_files, dispatch_context
from devkit.runtime.region_lock import directory_lock


def registry(entry):
    return entry.with_name(".devkit-entries.json")


def load(path):
    if path.is_symlink():
        raise ValueError(f"入口登记经过符号链接：{path}")
    if not path.exists():
        return {}
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"入口登记无效：{path}")
    return data


def install(output, shared):
    output = output.absolute()
    shared = shared.absolute()
    if output.name != "devkit" or shared.name != "devkit" or not os.access(shared, os.X_OK):
        raise ValueError("请指定名为 devkit 的新入口和可执行的共享 CLI")
    if output.resolve() == shared.resolve() or output.parent.resolve() == shared.parent.resolve():
        raise ValueError("日常入口与原共享 CLI 须位于不同目录")
    if not project_program.current_source() or (Path(sys.prefix) / "uv-receipt.toml").exists():
        raise ValueError("请使用持久独立控制槽中经核验的 wheel 安装日常入口")
    path = registry(output)
    # Keep the original uv-owned entry intact. The separate directory is configured once.
    words = [sys.executable, "-IB", "-m", "devkit.core.daily_entry", str(path), str(shared), str(output)]
    script = "#!/bin/sh\n# devkit daily entry v1\nexec " + shlex.join(words) + ' "$@"\n'
    output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with output.open("x") as stream:
        stream.write(script)
    output.chmod(0o700)
    return output


def read_launcher(root, launcher):
    launcher = launcher.resolve(strict=True)
    if launcher.is_relative_to(root) or not launcher.is_file():
        raise ValueError("请从工作树外选择已核验的固定 launcher")
    # Older launchers already carry the complete literal. Read data without executing the script.
    tree = ast.parse(launcher.read_bytes())
    values = [
        node.value
        for node in tree.body
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "binding" for t in node.targets)
    ]
    if len(values) != 1:
        raise ValueError("固定 launcher 缺少唯一绑定")
    binding = ast.literal_eval(values[0])
    if binding["root"] != str(root):
        raise ValueError("launcher 所属工作树与目标不同")
    return {"launcher": str(launcher), "sha256": digest(launcher), "binding": binding}


def verify(record):
    if read_launcher(Path(record["binding"]["root"]), Path(record["launcher"])) != record:
        raise ValueError("固定 launcher 已变化，请核对原件")
    return project_program.verify_binding(record["binding"])


def check_adoption(root, version, source):
    data = json.loads(project_path(root, MANIFEST).read_text())
    adopted = data.get("update_source")
    if effective_version(data) != version or (adopted and adopted.get("pin") != source.pin):
        raise ValueError("模板版本或采用来源与目标槽不一致，请先完成升级或按原回执恢复")
    return data


def check_template(root, record):
    _, entry, python, version, source = verify(record)
    data = check_adoption(root, version, source)
    plan = json.loads(run(str(python), "-IB", "-m", "devkit.core.upgrade_worker", "plan", str(root), cwd=root))
    if plan["writes"] or plan["manual"] or plan["migrations"] or data.get("pending"):
        raise ValueError("目标模板有待采用或人工项，请先核对局部升级预览")
    for args in (["lint"], ["gen", "--check"]):
        run(str(python), "-IB", str(entry), *args, "--root", str(root), cwd=root)


def select(root, launcher, previous, apply, entry):
    root = root.resolve(strict=True)
    entry = entry or shutil.which("devkit")
    if not entry:
        raise ValueError("找不到日常入口，请用 --entry 指定已安装的 devkit")
    entry = Path(entry).absolute()
    path = registry(entry)
    lines = entry.read_text().splitlines()
    if (
        entry.is_symlink()
        or len(lines) != 3
        or lines[1] != "# devkit daily entry v1"
        or shlex.split(lines[2])[-4::2] != [str(path), str(entry)]
    ):
        raise ValueError("当前路径不是已安装的日常入口，请用 --entry 指定实际路径")
    if path.resolve().is_relative_to(root):
        raise ValueError("账户入口登记须在工作树之外")
    identity = update_regions.checkout_identity(root)
    update_regions.require_local_writer(identity)
    if identity.get("gitdir") and (reason := dispatch_context.missing_pointer(root)):
        raise ValueError(reason)
    record = read_launcher(root, launcher)
    before = load(path).get(str(root))
    current = before["active"]["launcher"] if before else None
    if current != (str(previous.absolute()) if previous else None) and (not before or before["active"] != record):
        raise ValueError(f"入口冲突，当前绑定为 {current}；核对后用 --previous 指定原 launcher")
    if before and before["active"] != record:
        for saved in (before["active"], *before["history"]):
            if saved["launcher"] == record["launcher"] and saved != record:
                raise ValueError("原 launcher 已被替换，请保留原件并为目标版本创建独立脚本")
            if (
                saved["binding"]["slot"] == record["binding"]["slot"]
                and saved["binding"]["source"] != record["binding"]["source"]
            ):
                raise ValueError("原槽已被替换，须为目标版本使用独立槽")
    with update_regions.checkout_lock(root, identity):
        if update_regions.checkout_identity(root) != identity:
            raise ValueError("工作树写者已变化，请重新预览")
        check_template(root, record)
        print(f"{root}：{current or '未登记'} → {record['launcher']} · {record['binding']['version']}")
        if not apply:
            return
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with directory_lock(path.parent):
            records = load(path)
            if records.get(str(root)) != before or update_regions.checkout_identity(root) != identity:
                raise ValueError("入口或写者在检查期间发生变化，请重新预览")
            history = list(before["history"]) if before else []
            if before and before["active"] != record and before["active"] not in history:
                history.append(before["active"])
            records[str(root)] = dict(
                active=record, history=history, common=identity.get("common"), gitdir=identity.get("gitdir")
            )
            atomic_files.atomic(path, json.dumps(records, ensure_ascii=False))
