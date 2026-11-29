"""Verify a project slot against its original wheel, independently of PATH."""

import argparse
import base64
import csv
import json
import os
import shlex
import shutil
import sys
import zipfile
from importlib import metadata
from pathlib import Path
from urllib.parse import unquote, urlsplit

from devkit import __version__
from devkit.core import update_install
from devkit.core.update_source import digest


def _uses_slot_python(lines, python):
    path = str(python)
    if lines[:1] == ["#!" + path]:
        return True
    # uv quotes even shell-safe paths when the interpreter is too long for a direct shebang.
    quoted = shlex.quote(path)
    forms = {quoted}
    if quoted == path:
        forms.add("'" + path + "'")
    return any(lines[:3] == ["#!/bin/sh", "'''exec' " + word + ' "$0" "$@"', "' '''"] for word in forms)


def wheel_program(slot):
    python = slot / "bin/python"
    entry = slot / "bin/devkit"
    (info,) = slot.glob("lib/python*/site-packages/devkit-*.dist-info")
    site = info.parent
    if not site.resolve().is_relative_to(slot.resolve()) or not (slot / "pyvenv.cfg").is_file():
        raise ValueError("请从项目专用 venv 的绝对入口执行")
    direct = json.loads((info / "direct_url.json").read_text())
    url = urlsplit(direct["url"])
    if url.scheme != "file" or url.netloc or "archive_info" not in direct:
        raise ValueError("项目槽需要可核验的原始本地 wheel")
    wheel = Path(unquote(url.path))
    source = update_install.wheel_identity(wheel, site)
    with zipfile.ZipFile(wheel) as archive:
        names = {name for name in archive.namelist() if name.startswith("devkit/") and not name.endswith("/")}
    installed = {
        path.relative_to(site).as_posix()
        for path in (site / "devkit").rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    }
    if not names or names != installed:
        raise ValueError("槽位包含额外或缺少的包文件")
    with (info / "RECORD").open(newline="") as records:
        entries = [row for row in csv.reader(records) if (site / row[0]).resolve() == entry.resolve()]
    actual = "sha256=" + base64.urlsafe_b64encode(bytes.fromhex(digest(entry))).decode().rstrip("=")
    if len(entries) != 1 or entries[0][1] != actual or not os.access(entry, os.X_OK):
        raise ValueError("项目 CLI 入口与安装记录不一致")
    if entry.is_symlink() or not python.is_file():
        raise ValueError("请绑定专用槽位的原始可执行入口")
    if not _uses_slot_python(entry.read_text().splitlines(), python):
        raise ValueError("项目 CLI 的 shebang 未指向本槽解释器；请在目标路径重新安装 wheel")
    return metadata.PathDistribution(info).version, source, site


def current_source():
    """Return only a source that describes the code executing this command."""
    slot = Path(sys.prefix)
    try:
        version, source, site = wheel_program(slot)
        if version == __version__ and Path(__file__).resolve().is_relative_to(site.resolve() / "devkit"):
            return source.record()
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile):
        pass
    if (slot / "uv-receipt.toml").is_file():
        try:
            installed = update_install.installed()
            if (
                Path(installed.python).parent.parent == slot
                and installed.version == __version__
                and Path(__file__).resolve().is_relative_to(slot.resolve())
            ):
                return installed.source.record()
        except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile):
            pass
    return None


def root_identity(root):
    if not (root / ".devkit/manifest.json").is_file():
        raise ValueError("目标缺少项目清单")
    st = root.stat()
    return [st.st_dev, st.st_ino]


def verify_binding(binding):
    """Verify the same project, interpreter, entry and wheel for both entry modes."""
    root = Path(binding["root"])
    slot = Path(binding["slot"])
    entry = slot / "bin/devkit"
    python = slot / "bin/python"
    version, source, _ = wheel_program(slot)
    if (
        root_identity(root) != binding["project"]
        or root.resolve() != root
        or slot.resolve() != slot
        or version != binding["version"]
        or source.record() != binding["source"]
        or digest(entry) != binding["entry_sha"]
        or str(python.resolve(strict=True)) != binding["python"]
        or digest(python) != binding["python_sha"]
    ):
        raise ValueError("项目、程序或来源已改变，请核对后重新绑定")
    return root, entry, python, version, source


def launch(binding, argv):
    """Called from the previously pinned wheel by the user-owned launcher."""
    root, entry, python, version, source = verify_binding(binding)
    slot = entry.parent.parent
    discovery_args = None
    codex_args = None
    if argv[:1] == ["codex"]:
        codex_args = parse_codex(argv[1:])
    elif argv[:2] == ["update", "--discover"]:
        parser = argparse.ArgumentParser(prog="项目入口 update --discover", allow_abbrev=False)
        parser.add_argument("--repository", type=Path)
        parser.add_argument("--json", action="store_true")
        options = parser.parse_args(argv[2:])
        discovery_args = ["update", "--discover", "--root", str(root)]
        if options.repository:
            discovery_args.extend(["--repository", str(options.repository.resolve(strict=True))])
        if options.json:
            discovery_args.append("--json")
    elif argv not in (["doctor"], ["update"], ["update", "--dry-run"]):
        raise ValueError(
            "用法：项目入口 doctor | update [--dry-run] | update --discover [--json] [--repository Kit] | codex [exec]"
        )
    print(
        f"{root} · {entry} · {version} · {source.url} · SHA-256 {source.pin}",
        file=sys.stderr if discovery_args else sys.stdout,
        flush=True,
    )
    launcher = str(Path(sys.argv[0]).absolute())
    os.chdir(root)
    os.environ["PATH"] = str(entry.parent) + os.pathsep + os.environ.get("PATH", "")
    os.environ.pop("PYTHONPATH", None)
    os.environ.pop("PYTHONHOME", None)
    os.environ["VIRTUAL_ENV"] = str(slot)
    os.environ["CODEX_HOME"] = binding["codex_home"]
    if discovery_args:
        # Transfer only the identity checked above to the isolated slot interpreter.
        verified = dict(status="verified", launcher=launcher, slot=str(slot), version=version, source=source.record())
        code = "from devkit.core.release_project import discover_bound; discover_bound()"
        os.execv(python, [str(python), "-IB", "-c", code, str(entry), json.dumps(verified), *discovery_args])
    if codex_args is not None:
        launch_codex(root, version, codex_args)
    args = ["doctor"] if argv == ["doctor"] else ["upgrade", "--dry-run" if "--dry-run" in argv else "--apply"]
    os.execv(python, [str(python), "-IB", str(entry), *args, "--root", str(root)])


def parse_codex(argv):
    parser = argparse.ArgumentParser(prog="项目入口 codex", allow_abbrev=False)
    parser.add_argument("action", nargs="?", choices=["exec"])
    parser.add_argument("--skills", nargs="+", default=[])
    parser.add_argument("--exclude-path", action="append", default=[])
    return parser.parse_args(argv)


def launch_codex(root, version, codex_args):
    from devkit.core import codex_skills, project_roles
    from devkit.core.upgrade_plan import effective_version
    from devkit.migrations import version_key
    from devkit.runtime.gen_adapters_build import load_config

    have = effective_version(json.loads((root / ".devkit/manifest.json").read_text()))
    if version_key(have) != version_key(version):
        raise ValueError(f"项目模板 {have} 与槽位 {version} 不同，请先核对项目更新")
    config, listing = project_roles.state(root, skills=True)
    _, issues = project_roles.effective(root, config)
    if issues:
        raise ValueError("角色不一致，暂缓 Kit 会话；先用项目入口 doctor 核对：" + "；".join(issues))
    codex = shutil.which("codex")
    if not codex:
        raise ValueError("找不到 Codex")
    options = ["exec", "-C", str(root), "-"] if codex_args.action else ["-C", str(root)]
    overrides = [
        "-c",
        "allow_login_shell=false",
        "-c",
        "shell_environment_policy.set.PATH=" + json.dumps(os.environ["PATH"]),
    ]
    selection = codex_skills.project_config(
        root, load_config(root / "toolkit"), config, listing, codex_args.skills, codex_args.exclude_path
    )
    if selection:
        overrides += ["-c", selection]
    os.execv(codex, [codex, "--no-daemon", *overrides, *options])


def create_launcher(root, output, sha256):
    root = root.resolve(strict=True)
    slot = Path(sys.prefix).resolve(strict=True)
    entry = slot / "bin/devkit"
    python = slot / "bin/python"
    version, source, site = wheel_program(slot)
    if (
        sha256 != source.pin
        or version != __version__
        or not Path(__file__).resolve().is_relative_to(site.resolve() / "devkit")
    ):
        raise ValueError("请使用与预期 SHA-256 一致的已安装 wheel")
    output = output.absolute()
    if output.resolve().is_relative_to(root) or output.resolve().is_relative_to(slot):
        raise ValueError("启动脚本须放在项目和程序槽之外的自有目录")
    binding = dict(
        root=str(root),
        project=root_identity(root),
        codex_home=str(Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).resolve()),
        slot=str(slot),
        version=version,
        source=source.record(),
        python=str(python.resolve()),
        python_sha=digest(python),
        entry_sha=digest(entry),
    )
    # Import verification code from the pinned artifact, independently of the mutable slot.
    script = f"""#!{python.resolve()} -IS
import hashlib, sys
binding = {binding!r}
wheel = binding['source']['url']
try:
    with open(wheel, 'rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != binding['source']['pin']:
            raise ValueError('固定 wheel 已改变')
    sys.path.insert(0, wheel)
    from devkit.core.project_program import launch
    launch(binding, sys.argv[1:])
except Exception as exc:
    sys.exit(f'项目入口受阻：{{exc}}')
"""
    with output.open("x", encoding="utf-8") as stream:
        stream.write(script)
    output.chmod(0o700)
    return output


if __name__ == "__main__":
    # Prepare a daily Agent session with the selected slot's own roles and dependencies.
    launch_codex(Path(sys.argv[1]), __version__, parse_codex(sys.argv[2:]))
