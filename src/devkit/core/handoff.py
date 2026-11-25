"""交接检查：节点交付评审前的自检（只读，不改文件）。"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from devkit.runtime import contracts_check, docs_lint, run_tests

SECTIONS = ("已完成的验收项", "如何复现与验证", "回退方式")


def sections(text: str) -> dict[str, str]:
    out: dict[str, list[str]] = {}
    cur = None
    for ln in text.splitlines():
        if ln.startswith("## "):
            cur = ln[3:].strip()
            out[cur] = []
        elif cur is not None:
            out[cur].append(ln)
    return {k: "\n".join(v) for k, v in out.items()}


def has_content(body: str) -> bool:
    stripped = re.sub(r"^\s*(?:[-*]\s*(?:\[[ xX]\])?|\d+\.)\s*$", "", body, flags=re.M)
    return bool(stripped.strip())


def check_handoff_doc(node_dir: Path) -> list[str]:
    path = node_dir / "HANDOFF.md"
    if not path.is_file():
        return [f"缺少 {path.name}"]
    text = path.read_text(encoding="utf-8")
    issues = []
    if "{{" in text:
        issues.append("HANDOFF.md 还有 {{ 占位符")
    secs = sections(text)
    for s in SECTIONS:
        if not has_content(secs.get(s, "")):
            issues.append(f"HANDOFF.md「{s}」没有内容")
    return issues


def changelog_changed(root: Path, rel: str, base: str) -> str | None:
    """CHANGELOG 相对 base 有改动返回 None，否则返回问题说明。"""

    def git(*a: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *a], cwd=root, text=True, capture_output=True)

    if git("rev-parse", "--verify", "-q", f"{base}^{{commit}}").returncode != 0:
        return f"找不到基准分支 {base}"
    if git("diff", "--name-only", base, "--", rel).stdout.strip():
        return None
    if git("ls-files", "--others", "--exclude-standard", "--", rel).stdout.strip():
        return None
    return f"{rel} 相对 {base} 没有改动"


def quiet(fn, *args: str) -> int:
    """运行检查入口，丢弃其输出，只取退出码。"""
    import contextlib
    import io

    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return fn(list(args))


def check_handoff(root: Path, node: str, base: str = "main") -> list[str]:
    root = root.resolve()
    node_dir = root / "modules" / node
    if not node_dir.is_dir():
        return [f"节点 modules/{node} 不存在"]
    issues = check_handoff_doc(node_dir)
    if msg := changelog_changed(root, f"modules/{node}/CHANGELOG.md", base):
        issues.append(msg)
    if quiet(docs_lint.main, "--root", str(root)) != 0:
        issues.append("文档检查有错误（运行 devkit lint）")
    if quiet(run_tests.main, "--root", str(root), "--", f"modules/{node}") != 0:
        issues.append(f"modules/{node} 的测试没有通过（运行 devkit test -- modules/{node}）")
    if contracts_check.check(root):
        issues.append("契约检查有错误（运行 devkit contracts check）")
    return issues


def report(issues: list[str]) -> int:
    if not issues:
        print("可评审")
        return 0
    shown = issues[:8]
    print(f"不可评审，问题 {len(issues)} 条：", file=sys.stderr)
    for i in shown:
        print(f"- {i}", file=sys.stderr)
    if len(issues) > len(shown):
        print(f"- ……还有 {len(issues) - len(shown)} 条", file=sys.stderr)
    return 1
