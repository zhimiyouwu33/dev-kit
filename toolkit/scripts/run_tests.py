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
import os
import shlex
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections.abc import Sequence
from pathlib import Path
from typing import NamedTuple

try:
    from . import envcheck, langinfo
    from .junit_report import node_summary_reporter, parse_junit, report
    from .pytest_policy import COLLECT_ONLY, EMPTY_DEFAULT, default_cmd, with_policy_file
except ImportError:
    import envcheck  # type: ignore[no-redef]
    import langinfo  # type: ignore[no-redef]
    from junit_report import node_summary_reporter, parse_junit, report  # type: ignore[no-redef]
    from pytest_policy import COLLECT_ONLY, EMPTY_DEFAULT, default_cmd, with_policy_file  # type: ignore[no-redef]

NO_TESTS = 5  # 显式选择没有命中。pytest 原生也使用此码。
NODE_SELECTION_OPTIONS = {"--test-name-pattern", "--test-skip-pattern", "--test-only", "--test-shard"}
NODE_VALUE_OPTIONS = {
    "--test-name-pattern",
    "--test-skip-pattern",
    "--test-shard",
    "--test-concurrency",
    "--test-timeout",
    "--test-isolation",
    "--experimental-test-isolation",
    "--test-reporter",
    "--test-reporter-destination",
    "--test-global-setup",
    "--test-random-seed",
    "--test-rerun-failures",
    "--test-coverage-branches",
    "--test-coverage-exclude",
    "--test-coverage-functions",
    "--test-coverage-include",
    "--test-coverage-lines",
    "--import",
    "--require",
    "-r",
    "--env-file",
    "--env-file-if-exists",
    "--conditions",
    "-C",
    "--title",
    "--loader",
    "--experimental-loader",
}
INTEGRATION_SCOPE = "modules/integration/tests"


class RunResult(NamedTuple):
    code: int
    counts: dict | None
    lines: list[str]


def node_cmd(root: Path, extra: list[str], junit: Path) -> tuple[list[str] | None, bool]:
    """展开项目测试目录，保留 Node 原生文件与选项，记录是否显式筛选。"""
    ordered, ignored, relocated = [], [], []
    has_path = names_selected = positional = after_flag = False
    args = iter(extra)
    for arg in args:
        if not positional and arg == "--":
            ordered.append((arg, False))
            positional = True
        elif not positional and arg.startswith("--ignore="):
            ignored.append((root / arg.removeprefix("--ignore=")).resolve())
        elif not positional and arg.startswith("-"):
            selection_option = arg.partition("=")[0] in NODE_SELECTION_OPTIONS
            names_selected |= selection_option
            # Kit accepts filters after a path, while Node requires them before its first file.
            options = relocated if has_path and selection_option else ordered
            options.append((arg, False))
            after_flag = "=" not in arg
            if arg in NODE_VALUE_OPTIONS and (value := next(args, None)) is not None:
                options.append((value, False))
                after_flag = False
        else:
            if positional and arg.startswith("-"):
                arg = str((root / arg).resolve())
            target = root / arg
            is_path = positional or not after_flag or target.exists() or arg.endswith(langinfo.TEST_SUFFIXES)
            has_path |= is_path
            candidates = langinfo.node_test_files(root, [arg]) if is_path and target.is_dir() else [arg]
            ordered.extend((item, is_path) for item in candidates)
            after_flag = False
    if not has_path:
        files = langinfo.node_test_files(root, [*langinfo.node_workspaces(root), INTEGRATION_SCOPE])
        ordered.extend((item, True) for item in files)
    kept = [
        (arg, is_path)
        for arg, is_path in ordered
        if not is_path or not any((root / arg).resolve().is_relative_to(path) for path in ignored)
    ]
    insertion = next((i for i, (arg, is_path) in enumerate(kept) if is_path or arg == "--"), len(kept))
    kept[insertion:insertion] = relocated
    arguments = [arg for arg, _ in kept]
    selected = has_path or names_selected
    if not any(is_path for _, is_path in kept):
        if not arguments or arguments == ["--"]:
            return None, selected
        # 给 Node 一个空文件验证原生参数，防止它改用默认全量发现。
        empty = junit.with_name("empty.mjs")
        empty.touch()
        if not positional:
            arguments.append("--")
        arguments.append(str(empty))
    reporters = ["--test-reporter=spec", "--test-reporter-destination=stdout"]
    reporters += ["--test-reporter=junit", f"--test-reporter-destination={junit}"]
    return ["node", "--test", *reporters, *node_summary_reporter(junit), *arguments], selected


def run(
    root: Path,
    extra: list[str],
    *,
    command: str | None = None,
    junit_path: str | None = None,
    require_all: bool = False,
    case_scope: str | Sequence[str] | None = None,
) -> RunResult:
    parent = Path(tempfile.gettempdir()) / "devkit-tests" / root.name
    parent.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix=time.strftime("%Y%m%d-%H%M%S-"), dir=parent))
    log = run_dir / "output.log"
    node = command is None and langinfo.project_lang(root) == "node"
    node_selected = False
    if command:
        cmd = shlex.split(command) + extra
        junit = (root / junit_path) if junit_path else run_dir / "junit.xml"
    elif node:
        junit = run_dir / "junit.xml"
        if require_all and langinfo.node_test_filter(os.environ.get("NODE_OPTIONS", ""), NODE_SELECTION_OPTIONS):
            log.write_text("架构检查遇到 NODE_OPTIONS 测试筛选，须完整执行所选文件。\n", encoding="utf-8")
            return RunResult(2, None, ["架构检查受 NODE_OPTIONS 测试筛选影响", f"完整日志：{log}"])
        cmd, node_selected = node_cmd(root, extra, junit)
        if cmd is None:
            log.write_text("没有找到 node:test 测试文件\n", encoding="utf-8")
            code = NO_TESTS if node_selected else 0
            status = "选择未命中" if node_selected else "无需执行（没有测试）"
            return RunResult(code, None, [f"测试：{status}", f"完整日志：{log}"])
    else:
        junit = run_dir / "junit.xml"
        reporting = [f"--rootdir={root}", "-o", "junit_family=xunit1"] if case_scope else []
        selection = ["--devkit-require-all"] if require_all else []
        cmd = with_policy_file(default_cmd(root), run_dir) + selection + [f"--junitxml={junit}", *reporting, *extra]

    drift = envcheck.env_status(root)[0] == "drift"
    start = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=root, text=True, capture_output=True, check=False)
        code, out = p.returncode, p.stdout + p.stderr
    except FileNotFoundError as e:
        code, out = 127, f"找不到测试命令：{e}"
    elapsed = time.monotonic() - start
    log.write_text(f"$ {shlex.join(cmd)}\n{out}", encoding="utf-8")
    default_pytest = not command and not node
    empty_default = default_pytest and code == EMPTY_DEFAULT
    collected_only = default_pytest and code == COLLECT_ONLY
    if empty_default or collected_only:
        code = 0
    status = "选择未命中" if default_pytest and code == NO_TESTS else None

    res = None
    if junit.exists():
        try:
            res = parse_junit(
                junit,
                root,
                node=node,
                case_scope=case_scope,
                node_summary=junit.with_suffix(".jsonl") if node else None,
            )
        except (ET.ParseError, KeyError, ValueError, OSError, StopIteration):
            res = None
    if node and code == 0 and res is not None and res["tests"] == 0:
        if node_selected:
            code, status = NO_TESTS, "选择未命中"
        else:
            empty_default = True
    if empty_default or collected_only:
        label = "仅收集（未执行测试）" if collected_only else "无需执行（没有测试）"
        lines = [f"测试：{label}", f"完整日志：{log}"]
        if res is not None:
            lines.append(f"JUnit：{junit}")
    else:
        lines = report(code, res, log, junit, elapsed, out, status=status)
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
    ap.add_argument("--require-passed-in", action="append", help=argparse.SUPPRESS)
    ap.add_argument("rest", nargs=argparse.REMAINDER, help="`--` 之后的参数原样传给测试命令")
    a = ap.parse_args(argv)

    root = Path(a.root).resolve()
    extra = a.rest[1:] if a.rest[:1] == ["--"] else a.rest
    result = run(root, extra, command=a.cmd, junit_path=a.junit, case_scope=a.require_passed_in)
    if not result.code and a.require_passed_in and not (result.counts or {}).get("passed"):
        print("测试：指定范围没有实际通过的用例")
        print("\n".join(result.lines[1:]))
        return NO_TESTS
    print("\n".join(result.lines))
    return result.code


if __name__ == "__main__":
    sys.exit(main())
