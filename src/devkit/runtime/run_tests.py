#!/usr/bin/env python3
"""运行测试，只输出摘要；完整输出写进系统临时目录（需求 F5）。

主会话和节点 Agent 不直接读测试的原始输出，由本脚本或 tester 子 Agent 转述。
结果从 JUnit XML 解析（ADR 0008），所以任何能产出 JUnit XML 的测试工具都能用。

用法：
  python3 toolkit/scripts/run_tests.py                     自动选 pytest
  python3 toolkit/scripts/run_tests.py -- tests/test_x.py  `--` 之后的参数传给测试命令
  python3 toolkit/scripts/run_tests.py --cmd "npm test" --junit reports/junit.xml
退出码与测试命令一致。只用标准库。
"""

from __future__ import annotations

import argparse
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

try:
    from . import envcheck
except ImportError:
    import envcheck  # type: ignore[no-redef]

NO_TESTS = 5  # pytest 的退出码：没有收集到测试
MAX_FAILURES = 5
MSG_CHARS = 160
TAIL_LINES = 10
LOC_RE = re.compile(r"^(\S+?\.\w+):(\d+):", re.M)


def default_cmd(root: Path) -> list[str]:
    """默认 pytest 命令：有 .venv 用它；没有但是 uv 项目就用 uv run；否则用当前解释器。"""
    venv_py = root / ".venv" / "bin" / "python"
    if venv_py.exists():
        return [str(venv_py), "-m", "pytest"]
    uv = shutil.which("uv")
    if (root / "pyproject.toml").is_file() and uv:
        return [uv, "run", "--frozen", "pytest"]
    return [sys.executable, "-m", "pytest"]


def one_line(text: str) -> str:
    s = " ".join((text or "").split())
    return s if len(s) <= MSG_CHARS else s[: MSG_CHARS - 1] + "…"


def parse_junit(path: Path) -> dict:
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    total = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0, "time": 0.0}
    failed = []
    for s in suites:
        for k in ("tests", "failures", "errors", "skipped"):
            total[k] += int(s.get(k, 0) or 0)
        total["time"] += float(s.get("time", 0) or 0)
        for case in s.iter("testcase"):
            for kind in ("failure", "error"):
                el = case.find(kind)
                if el is None:
                    continue
                body = el.text or ""
                locs = LOC_RE.findall(body)
                loc = f"{locs[-1][0]}:{locs[-1][1]}" if locs else ""
                name = "::".join(x for x in (case.get("classname", ""), case.get("name", "")) if x)
                msg = el.get("message") or (body.strip().splitlines() or [""])[-1]
                failed.append((name, kind, one_line(msg), loc))
    total["passed"] = total["tests"] - total["failures"] - total["errors"] - total["skipped"]
    total["failed"] = failed
    return total


def report(code: int, res: dict | None, log: Path, junit: Path, elapsed: float, out: str) -> list[str]:
    if res is None:
        lines = [f"测试：无法解析结果（退出码 {code}，用时 {elapsed:.1f}s），输出末尾："]
        lines += ["  " + ln for ln in out.strip().splitlines()[-TAIL_LINES:]]
        return lines + [f"完整日志：{log}"]
    verdict = "通过" if code == 0 and not res["failed"] else "失败"
    lines = [
        f"测试：{verdict}（通过 {res['passed']}，失败 {res['failures']}，错误 {res['errors']}，"
        f"跳过 {res['skipped']}，用时 {res['time']:.1f}s，退出码 {code}）"
    ]
    for i, (name, kind, msg, loc) in enumerate(res["failed"][:MAX_FAILURES], 1):
        where = f"（{loc}）" if loc else ""
        lines.append(f"  {i}. [{kind}] {name}{where}：{msg}")
    if len(res["failed"]) > MAX_FAILURES:
        lines.append(f"  ……还有 {len(res['failed']) - MAX_FAILURES} 条，见 JUnit 文件")
    lines.append(f"完整日志：{log}")
    lines.append(f"JUnit：{junit}")
    return lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--cmd", help="测试命令；不给则用 pytest，并自动加 --junitxml")
    ap.add_argument("--junit", help="测试命令自己写出的 JUnit XML 路径（配合 --cmd）")
    ap.add_argument("rest", nargs=argparse.REMAINDER, help="`--` 之后的参数原样传给测试命令")
    a = ap.parse_args(argv)

    root = Path(a.root).resolve()
    run_dir = Path(tempfile.gettempdir()) / "devkit-tests" / root.name / time.strftime("%Y%m%d-%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    log = run_dir / "output.log"
    extra = a.rest[1:] if a.rest[:1] == ["--"] else a.rest
    if a.cmd:
        cmd = shlex.split(a.cmd) + extra
        junit = (root / a.junit) if a.junit else run_dir / "junit.xml"
    else:
        junit = run_dir / "junit.xml"
        cmd = default_cmd(root) + [f"--junitxml={junit}"] + extra

    drift = envcheck.env_status(root)[0] == "drift"
    start = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=root, text=True, capture_output=True)
        code, out = p.returncode, p.stdout + p.stderr
    except FileNotFoundError as e:
        code, out = 127, f"找不到测试命令：{e}"
    elapsed = time.monotonic() - start
    log.write_text(f"$ {shlex.join(cmd)}\n{out}", encoding="utf-8")
    if not a.cmd and code == NO_TESTS:  # pytest 退出码 5：没有收集到测试，新项目还没有节点时属正常
        print(f"测试：通过（没有测试）\n完整日志：{log}")
        return 0

    res = None
    if junit.exists():
        try:
            res = parse_junit(junit)
        except ET.ParseError:
            res = None
    if drift:
        print("环境：与锁文件不一致，先运行 uv sync")
    print("\n".join(report(code, res, log, junit, elapsed, out)))
    return code


if __name__ == "__main__":
    sys.exit(main())
