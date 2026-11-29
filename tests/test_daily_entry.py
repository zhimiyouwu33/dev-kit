"""Exercise directory switching, activation and recovery with real, independent wheel installs."""

import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from design_pilot import PORT
from test_r2_tickets import prepare

from devkit import __version__

REPO = Path(__file__).resolve().parents[1]
ARCHIVES = {
    "0.2.0a15": (
        "upstream-assets/index-review/kit-release.zip",
        "ba301a57ffc54068c45df21368e128f3e815be410eb81334fe9e0c38304f83ed",
    ),
    "0.2.0a16": (
        "release-lifecycle/scope-release.zip",
        "ca4e1b35c2654a5b6c3b4563a15bb4502cec8ddc3f7196d839ee0d6656979b0b",
    ),
}


@pytest.mark.skipif(not shutil.which("uv"), reason="需要 uv 安装隔离槽")
def test_installed_daily_entry_journey(tmp_path, monkeypatch):
    def call(*args, cwd=tmp_path, ok=True, stdin=None):
        result = subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, text=True)
        if ok:
            assert result.returncode == 0, result.stdout + result.stderr
        return result

    for var in ("XDG_CONFIG_HOME", "XDG_STATE_HOME", "CODEX_HOME"):
        monkeypatch.setenv(var, str(tmp_path / var))
    for var in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(var, raising=False)
    wheels = tmp_path / "wheels"
    call("uv", "build", "--wheel", "--out-dir", wheels, REPO)
    cli, pins = {}, {}
    for version in (*ARCHIVES, __version__):
        name = f"devkit-{version}-py3-none-any.whl"
        wheel = wheels / name
        if version in ARCHIVES:
            archive, pin = ARCHIVES[version]
            with zipfile.ZipFile(REPO / "docs/handoff" / archive) as original:
                wheel.write_bytes(original.read(name))
            assert hashlib.sha256(wheel.read_bytes()).hexdigest() == pin
        slot = tmp_path / ("slot-" + version)
        call("uv", "venv", "--python", sys.executable, slot)
        call("uv", "pip", "install", "--python", slot / "bin/python", wheel)
        cli[version] = slot / "bin/devkit"
        pins[version] = hashlib.sha256(wheel.read_bytes()).hexdigest()

    first, second = "0.2.0a16", "0.2.0a15"
    control = cli[__version__]
    call("uv", "pip", "install", "--python", cli[first].with_name("python"), f"pytest=={pytest.__version__}")
    pilot = prepare(tmp_path, command=[str(cli[first])])
    pilot.approve("fixture approval")
    a, b = pilot.root, tmp_path / "bravo"
    daily = tmp_path / "neutral bin/devkit"
    shared = tmp_path / "account-bin/devkit"
    monkeypatch.setenv("UV_TOOL_DIR", str(tmp_path / "account-tools"))
    monkeypatch.setenv("UV_TOOL_BIN_DIR", str(shared.parent))
    call("uv", "tool", "install", "--python", sys.executable, wheels / f"devkit-{second}-py3-none-any.whl")
    call(control, "entry", "install", "--output", daily, "--shared", shared)
    # Each bash starts with the same persistent startup configuration, including newly launched children.
    rc = tmp_path / "bashrc"
    rc.write_text('export PATH="$NEUTRAL:$PATH"\n')
    monkeypatch.setenv("NEUTRAL", str(daily.parent))
    monkeypatch.setenv("BASH_ENV", str(rc))

    def shell(script, *args, cwd=tmp_path, ok=True):
        return call("bash", "-ec", script, "bash", *args, cwd=cwd, ok=ok)

    def launcher(project, version):
        path = tmp_path / f"{project.name}-{version}"
        call(cli[version], "launcher", "--root", project, "--output", path, "--sha256", pins[version])
        return path

    def select(project, target, *args, ok=True):
        return call(control, "entry", "select", "--entry", daily, "--root", project, "--launcher", target, *args, ok=ok)

    call(cli[second], "init", b, "--name", "bravo")
    call("git", "init", "-b", "main", b)
    old, other = launcher(a, first), launcher(b, second)
    select(a, old)
    assert "缺少日常绑定" in shell("devkit --version", cwd=a, ok=False).stderr
    select(a, old, "--apply")
    select(b, other, "--apply")
    expected = [f"devkit {first}", f"devkit {second}", f"devkit {second}"]
    assert (
        shell(
            'cd "$1/docs"; devkit --version; cd "$2"; devkit --version; cd "$3"; devkit --version', a, b, tmp_path
        ).stdout.splitlines()
        == expected
    )
    interactive = call("bash", "--noprofile", "--rcfile", rc, "-ic", "devkit --version", cwd=a)
    assert interactive.stdout.strip() == expected[0]
    if shutil.which("rtk"):
        assert shell("rtk proxy devkit --version", cwd=a).stdout.strip() == expected[0]
    shell("devkit asset show", cwd=a)
    discovery = shell('devkit update --json --discover --root . --repository "$1"', REPO, cwd=a)
    info = json.loads(discovery.stdout)
    assert info["running"]["version"] == first
    assert info["project"]["value"]["launcher_binding"]["launcher"] == str(old)
    assert info["installed"]["value"]["entry"] == str(shared)
    missing = shell('devkit update --json --discover --root "$1" --repository "$2"', tmp_path / "missing", REPO, cwd=a)
    assert json.loads(missing.stdout)["project"]["status"] == "unknown"
    preview = shell(
        'devkit update --dry-run --channel fixed --wheel "$1" --sha256 "$2"',
        wheels / f"devkit-{first}-py3-none-any.whl",
        pins[first],
        cwd=b,
    )
    assert str(shared) in preview.stdout
    child = tmp_path / "child.py"
    child.write_text(
        "import subprocess, sys\nfrom pathlib import Path\n"
        "Path(sys.argv[2]).write_bytes(subprocess.check_output(['devkit','--version'],cwd=sys.argv[1]))\n"
    )
    observed = tmp_path / "child-version"
    shell('devkit test --cmd "$1"', shlex.join([sys.executable, str(child), str(b), str(observed)]), cwd=a)
    assert observed.read_text().strip() == expected[1]
    doctor = shell("devkit doctor", cwd=a, ok=False)
    assert "通过 CLI 安装身份" in doctor.stdout and str(cli[first]) in doctor.stderr
    shell('devkit spawn "$1" --ticket T2 --root "$2"', PORT, a, cwd=a)
    task = pilot.worktree(PORT)
    assert shell("devkit --version", cwd=task).stdout.strip() == expected[0]
    ref = "refs/worktree/devkit-dispatch"
    valid = call("git", "rev-parse", ref, cwd=task).stdout.strip()
    partial = call(
        "git",
        "hash-object",
        "-w",
        "--stdin",
        cwd=task,
        stdin=json.dumps({"program": {"entry": str(cli[first]), "resolved": str(cli[first])}}),
    ).stdout.strip()
    call("git", "update-ref", ref, partial, cwd=task)
    assert "派发" in shell("devkit --version", cwd=task, ok=False).stderr
    call("git", "update-ref", ref, valid, cwd=task)
    new = launcher(a, __version__)
    original = (daily.parent / ".devkit-entries.json").read_bytes()
    assert select(a, new, "--previous", old, "--apply", ok=False).returncode == 1
    assert (daily.parent / ".devkit-entries.json").read_bytes() == original
    call(control, "upgrade", "--root", a, "--apply", stdin="y\n")
    assert select(a, new, "--apply", ok=False).returncode == 1
    select(a, new, "--previous", old, "--apply")
    assert shell("devkit --version", cwd=a).stdout.strip() == f"devkit {__version__}"
    assert shell("devkit --version", cwd=b).stdout.strip() == expected[1]
    assert shell("devkit --version", cwd=task).stdout.strip() == expected[0]
    manifest = b / ".devkit/manifest.json"
    registry = daily.parent / ".devkit-entries.json"
    account = tmp_path / "account-tools/devkit/uv-receipt.toml"
    state = tmp_path / "XDG_STATE_HOME/devkit/update"

    def snapshot():
        return (manifest.read_bytes(), registry.read_bytes(), account.read_bytes(), sorted(state.glob("run-*")))

    own_help = call(cli[second], "update", "--root", ".", "--help", cwd=b)
    assert call(daily, "update", "--root", ".", "--help", cwd=b).stdout == own_help.stdout
    before = snapshot()
    for cwd in (a, tmp_path):
        rel = os.path.relpath(b, cwd)
        for argv in (
            ["upgrade", "--root", rel, "--apply"],
            ["upgrade", f"--roo={rel}", "--apply"],
            ["asset", "receive", "absent.zip", "--sha256", "0" * 64, "--apply", "--root", rel],
            ["update", "--root", rel, "--yes"],
            ["update", "--restore-cli", "absent", "--apply", "--root", rel],
            ["git", "checkpoint", "--root", rel],
        ):
            prefix = ["rtk", "proxy"] if shutil.which("rtk") else []
            blocked = call(*prefix, daily, *argv, cwd=cwd, ok=False, stdin="y\n")
            assert blocked.returncode == 1 and "跨工作树 --root" in blocked.stderr and not blocked.stdout
        report = call(daily, "doctor", "--root", rel, cwd=cwd, ok=False)
        assert str(cli[second]) in report.stderr and str(b) in report.stderr
        assets = call(daily, "asset", "show", f"--root={rel}", cwd=cwd)
        assert assets.stdout == call(cli[second], "asset", "show", "--root", b, cwd=b).stdout
    info = json.loads(call(daily, "update", "--discover", "--json", "--repository", REPO, "--root", b, cwd=a).stdout)
    assert info["running"]["version"] == __version__ and info["project"]["value"]["template_version"] == second
    assert info["project"]["value"]["launcher_binding"]["status"] == "unknown"
    short = call(daily, "update", "--disc", "--json", "--repository", REPO, "--root", b, cwd=a)
    assert json.loads(short.stdout)["project"] == info["project"]
    nested = b / "nested"
    call("git", "init", "-q", nested)
    blocked = call(daily, "update", "--root", nested, "--yes", cwd=tmp_path, ok=False)
    assert blocked.returncode == 1 and "跨工作树 --root" in blocked.stderr
    call(control, "upgrade", "--root", b, "--dry-run", cwd=a)
    assert snapshot() == before
    assert call(shared, "--version").stdout.strip() == expected[1]
    saved = other.read_bytes()
    other.write_bytes(saved + b"# changed\n")
    broken_read = call(daily, "asset", "show", "--root", b, cwd=a, ok=False)
    assert broken_read.returncode == 1 and "launcher 已变化" in broken_read.stderr
    broken_help = call(daily, "doctor", "--root", b, "--help", cwd=a, ok=False)
    assert broken_help.returncode == 1 and "launcher 已变化" in broken_help.stderr
    other.write_bytes(saved)
    assert select(task, new, "--apply", ok=False).returncode == 1
    original_launcher = new.read_bytes()
    new.write_bytes(original_launcher + b"#changed\n")
    broken = shell("devkit --version", cwd=a, ok=False)
    assert broken.returncode and "launcher 已变化" in broken.stderr and not broken.stdout
    new.write_bytes(original_launcher)
    (journal,) = (tmp_path / "XDG_STATE_HOME/devkit/update").glob("run-*/update.json")
    call(control, "update", "--root", a, "--restore-template", journal, "--yes")
    select(a, old, "--previous", new, "--apply")
    assert shell("devkit --version", cwd=a).stdout.strip() == expected[0]
