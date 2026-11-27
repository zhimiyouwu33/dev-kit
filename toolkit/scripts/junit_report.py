"""解析 pytest 与 node:test 的 JUnit 报告，生成有界的测试摘要。"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

MAX_FAILURES = 5
MSG_CHARS = 160
TAIL_LINES = 10
LOC_RE = re.compile(r"^(\S+?\.\w+):(\d+):", re.M)


def one_line(text: str) -> str:
    s = " ".join((text or "").split())
    return s if len(s) <= MSG_CHARS else s[: MSG_CHARS - 1] + "…"


def _case_loc(case: ET.Element, body: str, root: Path | None) -> str:
    locs = LOC_RE.findall(body)
    if locs:
        return f"{locs[-1][0]}:{locs[-1][1]}"
    f = case.get("file", "")  # node:test 把测试文件放在 testcase 的 file 属性里
    if f and root is not None:
        try:
            f = Path(f).relative_to(root).as_posix()
        except ValueError:
            pass
    return f


def parse_junit(path: Path, root: Path | None = None, *, node: bool = False, case_scope: str | None = None) -> dict:
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=node))
    tree = ET.parse(path, parser).getroot()
    suites = [tree] if tree.tag == "testsuite" else list(tree.iter("testsuite"))
    cases = list(tree.iter("testcase"))
    if case_scope and not node:
        # pytest 的 addopts 可能额外收集区外测试。xunit1 提供当前用例的源文件。
        if root is None:
            raise ValueError("按目录统计用例时需要项目根目录")
        boundary = (root / case_scope).resolve()
        cases = [c for c in cases if c.get("file") and (root / c.get("file")).resolve().is_relative_to(boundary)]
    nested = any(s.find(".//testsuite") is not None for s in suites)
    total = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0, "time": 0.0}
    from_cases = bool(case_scope) or not suites or nested  # node:test：没有 testsuite 层，或 describe 嵌套
    failed = []
    for case in cases:
        kinds = {k: case.find(k) for k in ("failure", "error", "skipped")}
        if from_cases:
            total["tests"] += 1
            total["time"] += float(case.get("time", 0) or 0)
            for k, el in kinds.items():
                total[k + "s" if k != "skipped" else k] += el is not None
        for kind in ("failure", "error"):
            el = kinds[kind]
            if el is None:
                continue
            body = el.text or ""
            name = "::".join(x for x in (case.get("classname", ""), case.get("name", "")) if x)
            msg = el.get("message") or (body.strip().splitlines() or [""])[-1]
            failed.append((name, kind, one_line(msg), _case_loc(case, body, root)))
    if not from_cases:
        for s in suites:
            for k in ("tests", "failures", "errors", "skipped"):
                total[k] += int(s.get(k, 0) or 0)
            total["time"] += float(s.get("time", 0) or 0)
    total["passed"] = total["tests"] - total["failures"] - total["errors"] - total["skipped"]
    if node:
        # node:test 会把空文件和空 describe 报作通过的 testcase。汇总排除了空 suite，
        # 仍需扣除以文件路径为名称的隐式用例。
        summary = dict(
            match.groups()
            for item in tree.iter(ET.Comment)
            if (match := re.fullmatch(r"\s*(pass|fail|cancelled|skipped|todo) (\d+)\s*", item.text or ""))
        )
        wrappers = sum(
            1
            for case in cases
            if case.get("file")
            and case.get("name") in (case.get("file"), _case_loc(case, "", root))
            and all(case.find(k) is None for k in ("failure", "error", "skipped"))
        )
        total["passed"] = max(0, int(summary["pass"]) - wrappers)
        total["failures"] = int(summary["fail"])
        total["errors"] = int(summary["cancelled"])
        total["skipped"] = int(summary["skipped"]) + int(summary["todo"])
        total["tests"] = sum(total[k] for k in ("passed", "failures", "errors", "skipped"))
    if case_scope and not node:
        total["passed_cases"] = [
            str(Path(c.get("file")).as_posix()) + "::" + c.get("name", "")
            for c in cases
            if c.get("classname") == ".".join(Path(c.get("file")).with_suffix("").parts)
            and all(c.find(tag) is None for tag in ("failure", "error", "skipped"))
        ]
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
