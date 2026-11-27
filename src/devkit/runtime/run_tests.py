#!/usr/bin/env python3
"""运行测试，只输出摘要；完整输出写进系统临时目录（需求 F5）。

主会话和节点 Agent 不直接读测试的原始输出，由本脚本或 tester 子 Agent 转述。
结果从 JUnit XML 解析（ADR 0008），所以任何能产出 JUnit XML 的测试工具都能用。

用法：
  python3 toolkit/scripts/run_tests.py                     自动选 pytest；Node 项目用 node --test
  python3 toolkit/scripts/run_tests.py -- tests/test_x.py  `--` 之后的参数传给测试命令
  python3 toolkit/scripts/run_tests.py --cmd "npm test" --junit reports/junit.xml
退出码与测试命令一致。只用标准库。
"""

from __future__ import annotations

import argparse
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import NamedTuple

try:
    from . import envcheck, langinfo
    from .junit_report import parse_junit, report
except ImportError:
    import envcheck  # type: ignore[no-redef]
    import langinfo  # type: ignore[no-redef]
    from junit_report import parse_junit, report  # type: ignore[no-redef]

NO_TESTS = 5  # pytest 的退出码：没有收集到测试
INTEGRATION_SCOPE = "modules/integration/tests"


class RunResult(NamedTuple):
    code: int
    counts: dict | None
    lines: list[str]


def default_cmd(root: Path) -> list[str]:
    """默认 pytest 命令：有 .venv 用它；没有但是 uv 项目就用 uv run；否则用当前解释器。"""
    venv_py = root / ".venv" / "bin" / "python"
    if venv_py.exists():
        return [str(venv_py), "-m", "pytest"]
    uv = shutil.which("uv")
    if (root / "pyproject.toml").is_file() and uv:
        return [uv, "run", "--frozen", "pytest"]
    return [sys.executable, "-m", "pytest"]


def node_cmd(root: Path, extra: list[str], junit: Path) -> list[str] | None:
    """node:test 命令；没有任何测试文件返回 None。目录参数换成其下的测试文件，文件原样传入。"""
    flags, files, has_path = [], [], False
    ignored: list[Path] = []
    for arg in extra:
        if arg.startswith("--ignore="):
            ignored.append((root / arg.removeprefix("--ignore=")).resolve())
            continue
        target = root / arg
        if not arg.startswith("-") and target.is_dir():
            has_path = True
            files += langinfo.node_test_files(root, [arg])
        elif not arg.startswith("-") and target.is_file():
            has_path = True
            files.append(arg)
        else:
            flags.append(arg)
    if not has_path:
        files = langinfo.node_test_files(root, [*langinfo.node_workspaces(root), INTEGRATION_SCOPE])
    if ignored:
        files = [f for f in files if not any((root / f).resolve().is_relative_to(p) for p in ignored)]
    if not files:
        return None
    files = list(dict.fromkeys(files))
    reporters = ["--test-reporter=spec", "--test-reporter-destination=stdout"]
    reporters += ["--test-reporter=junit", f"--test-reporter-destination={junit}"]
    return ["node", "--test", *reporters, *flags, *files]


def run(
    root: Path,
    extra: list[str],
    *,
    command: str | None = None,
    junit_path: str | None = None,
    case_scope: str | None = None,
) -> RunResult:
    parent = Path(tempfile.gettempdir()) / "devkit-tests" / root.name
    parent.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=parent))
    log = run_dir / "output.log"
    node = command is None and langinfo.project_lang(root) == "node"
    if command:
        cmd = shlex.split(command) + extra
        junit = (root / junit_path) if junit_path else run_dir / "junit.xml"
    elif node:
        junit = run_dir / "junit.xml"
        cmd = node_cmd(root, extra, junit)
        if cmd is None:
            log.write_text("没有找到 node:test 测试文件\n", encoding="utf-8")
            return RunResult(0, None, ["测试：通过（没有测试）", f"完整日志：{log}"])
    else:
        junit = run_dir / "junit.xml"
        reporting = [f"--rootdir={root}", "-o", "junit_family=xunit1"] if case_scope else []
        cmd = default_cmd(root) + [f"--junitxml={junit}", *reporting, *extra]

    drift = envcheck.env_status(root)[0] == "drift"
    start = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=root, text=True, capture_output=True)
        code, out = p.returncode, p.stdout + p.stderr
    except FileNotFoundError as e:
        code, out = 127, f"找不到测试命令：{e}"
    elapsed = time.monotonic() - start
    log.write_text(f"$ {shlex.join(cmd)}\n{out}", encoding="utf-8")
    if not command and not node and code == NO_TESTS:  # pytest 退出码 5：没有收集到测试，新项目还没有节点时属正常
        return RunResult(0, None, ["测试：通过（没有测试）", f"完整日志：{log}"])

    res = None
    if junit.exists():
        try:
            res = parse_junit(junit, root, node=node, case_scope=case_scope)
        except (ET.ParseError, KeyError, ValueError):
            res = None
    lines = report(code, res, log, junit, elapsed, out)
    if drift:
        lines.insert(0, "环境：与锁文件不一致，先运行 uv sync")
    return RunResult(code, res, lines)


def named_cases(root: Path, cases) -> list[dict]:
    """Select the actual pytest item, then check its report, not another test's display name."""
    reports = []
    for case in sorted(cases):
        path, _, _name = case.partition("::")
        result = run(root, [case], case_scope=path)
        print("\n".join(result.lines))
        counts = result.counts or {}
        if result.code or counts.get("passed_cases") != [case] or counts.get("tests") != 1:
            raise ValueError(f"独审指定用例未实际通过：{case}")
        reports.append({"nodeid": case, "counts": counts, "output": result.lines})
    return reports


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--cmd", help="测试命令；不给则用 pytest，并自动加 --junitxml")
    ap.add_argument("--junit", help="测试命令自己写出的 JUnit XML 路径（配合 --cmd）")
    ap.add_argument("rest", nargs=argparse.REMAINDER, help="`--` 之后的参数原样传给测试命令")
    a = ap.parse_args(argv)

    root = Path(a.root).resolve()
    extra = a.rest[1:] if a.rest[:1] == ["--"] else a.rest
    result = run(root, extra, command=a.cmd, junit_path=a.junit)
    print("\n".join(result.lines))
    return result.code


if __name__ == "__main__":
    sys.exit(main())
