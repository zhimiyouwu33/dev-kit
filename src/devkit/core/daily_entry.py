"""Route the daily command to the verified project, dispatch or shared program."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from devkit.core import project_program, release_project, update_regions
from devkit.core.brownfield import git
from devkit.core.entry_registry import check_adoption, load, verify
from devkit.core.manifest import MANIFEST, project_path
from devkit.runtime import dispatch_context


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


def discovery_call(argv):
    # --d is ambiguous with --dry-run. Every longer prefix of --discover is unique.
    return argv[:1] == ["update"] and any("--discover".startswith(arg) and arg.startswith("--di") for arg in argv[1:])


def command_root(argv, cwd_root, records):
    if argv[:1] == ["codex"] or not any(arg.partition("=")[0] in ("--r", "--ro", "--roo", "--root") for arg in argv):
        return cwd_root, argv
    # Read only routing options. Help and the rest of the command belong to the selected wheel.
    probe = argparse.ArgumentParser(add_help=False)
    probe.add_argument("--root")
    command = argv[0]
    if command in ("test", "git"):
        if command == "test":
            probe.add_argument("--cmd")
            probe.add_argument("--junit")
        probe.add_argument("rest", nargs=argparse.REMAINDER)
    options, _ = probe.parse_known_args(argv[1:])
    target = options.root
    if command == "git":
        # The historical git adapter extracts literal pairs even in its action remainder.
        rest = iter(options.rest)
        for option in rest:
            if option == "--root":
                target = next(rest, target)
    if target is None or discovery_call(argv):
        return cwd_root, argv
    directory = Path(target).resolve()
    target_root = managed_root(directory, records)
    # The unified updater can find a managed parent beyond a nested, unmanaged Git checkout.
    if command == "update" and cwd_root is None and target_root is None:
        target_root = update_regions.project(directory)
    if cwd_root == target_root:
        return cwd_root, argv
    if target_root and (command == "doctor" or (command == "asset" and argv[1:2] in (["show"], ["find"], ["compare"]))):
        # Older asset commands reject '..'. Pass the verified directory, retaining cwd for other arguments.
        end = argv.index("--") if "--" in argv else len(argv)
        return target_root, [*argv[:end], "--root", str(directory), *argv[end:]]
    raise ValueError(
        f"跨工作树 --root：当前 {Path.cwd()}，目标 {target}。请进入目标项目再执行，或使用已核验控制槽的绝对路径"
    )


def route(path, shared, output, argv):
    records = load(path)
    root, argv = command_root(argv, managed_root(Path.cwd(), records), records)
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
        if discovery_call(argv):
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
