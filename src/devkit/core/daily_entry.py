"""Select an explicitly enrolled, wheel-verified CLI for the current working tree."""

import ast
import json
import os
import shlex
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from devkit.core import project_program, release_project, update_regions
from devkit.core.brownfield import git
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
    words = [sys.executable, "-IB", "-m", __name__, str(path), str(shared), str(output)]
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


def managed_root(cwd, records):
    for folder in (cwd, *cwd.parents):
        if str(folder) in records or os.path.lexists(folder / ".devkit"):
            return folder
        if os.path.lexists(folder / ".git"):
            # A nested checkout is a separate project, even when it lives inside a bound one.
            break
    return None


def selected(root, records):
    project_path(root, MANIFEST).stat()
    identity = update_regions.checkout_identity(root)
    local = records.get(str(root))
    if identity.get("dispatch"):
        node, reason = dispatch_context.recover(root)
        if not node:
            raise ValueError(reason or "派发凭证无法确认")
        raw = json.loads(git(root, "cat-file", "blob", identity["dispatch"]))
        program = raw.get("program") or {}
        matches = []
        for registered_root, item in records.items():
            if item["common"] != identity["common"]:
                continue
            for record in (item["active"], *item["history"]):
                entry = str(Path(record["binding"]["slot"]) / "bin/devkit")
                if program.get("entry") == entry == program.get("resolved"):
                    if record["binding"]["root"] != registered_root:
                        raise ValueError("派发槽登记与原工作树冲突")
                    matches.append(record)
        if matches:
            if len({(r["binding"]["source"]["pin"], r["binding"]["codex_home"]) for r in matches}) != 1:
                raise ValueError("派发程序槽有多个版本或宿主，须核对原派发")
            return matches[0]
        raise ValueError("派发版本缺少已核验的原槽，须核对原票固定入口")
    if identity.get("gitdir") and (reason := dispatch_context.missing_pointer(root)):
        raise ValueError(reason)
    if not local:
        raise ValueError(f"{root} 缺少日常绑定，请从控制槽运行 entry select")
    if (
        local["active"]["binding"]["root"] != str(root)
        or local["gitdir"] != identity.get("gitdir")
        or local["common"] != identity.get("common")
    ):
        raise ValueError("绑定的 Git 工作树身份已变化")
    return local["active"]


def route(path, shared, output, argv):
    records = load(path)
    root = managed_root(Path.cwd(), records)
    if root is None:
        if argv[:1] in (["update"], ["doctor"]):
            os.environ["PATH"] = str(shared.parent) + os.pathsep + os.environ.get("PATH", "")
        if not shared.is_file() or shared.resolve() == output.resolve():
            raise ValueError(f"原共享 CLI 缺失或冲突：{shared}")
        os.execv(shared, [str(shared), *argv])
    record = selected(root, records)
    _, entry, python, version, source = verify(record)
    check_adoption(root, version, source)
    binding = record["binding"]
    os.environ.pop("PYTHONHOME", None)
    os.environ.pop("PYTHONPATH", None)
    os.environ["CODEX_HOME"] = binding["codex_home"]
    if argv[:1] == ["codex"]:
        # An ordinary new session inherits the neutral entry, including after a directory change.
        if Path(shutil.which("devkit") or "").absolute() != output:
            raise ValueError("新会话 PATH 未选中日常入口，请核对终端配置")
        os.execv(python, [str(python), "-IB", project_program.__file__, str(root), *argv[1:]])
    if argv[:1] == ["update"]:
        # The unified updater validates the original uv-managed account installation on PATH.
        os.environ["PATH"] = str(shared.parent) + os.pathsep + os.environ.get("PATH", "")
        if "--discover" in argv:
            from devkit.migrations import version_key

            if version_key(version) >= version_key("0.2.0a16"):
                verified = dict(
                    status="verified",
                    launcher=record["launcher"],
                    slot=str(entry.parent.parent),
                    version=version,
                    source=source.record(),
                )
                os.execv(
                    python,
                    [str(python), "-IB", release_project.__file__, str(root), str(entry), json.dumps(verified), *argv],
                )
    if argv[:1] == ["doctor"]:
        # Historical doctors equate the PATH program and slot entry during their own checks.
        os.environ["PATH"] = str(entry.parent) + os.pathsep + os.environ.get("PATH", "")
        print(f"日常入口 {output} · {root} · {entry} · {version} · {source.pin}", file=sys.stderr, flush=True)
    os.execv(python, [str(python), "-IB", str(entry), *argv])


ERRORS = (
    OSError,
    ValueError,
    KeyError,
    TypeError,
    SyntaxError,
    AttributeError,
    subprocess.SubprocessError,
    zipfile.BadZipFile,
)


if __name__ == "__main__":
    try:
        config, shared, output, *argv = sys.argv[1:]
        route(Path(config), Path(shared), Path(output), argv)
    except ERRORS as exc:
        sys.exit(f"日常入口受阻：{exc}")
