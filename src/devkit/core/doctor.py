"""devkit doctor 的检查编排（需求 K4）。"""

from __future__ import annotations

import contextlib
import io
import json
import re
from collections.abc import Callable
from pathlib import Path

from devkit import __version__
from devkit.core import vendor
from devkit.core.doctor_codex import check_agents, check_hooks, check_trust
from devkit.core.doctor_env import (
    check_git,
    check_lang_node,
    check_lang_python,
    check_optional_tools,
    check_python3,
    check_uv,
    probe_python3,
)
from devkit.core.doctor_names import check_names
from devkit.core.doctor_types import FAIL, OK, WARN, Check
from devkit.core.manifest import MANIFEST

__all__ = ["FAIL", "OK", "WARN", "Check", "run_checks"]


def check_claude_hooks(root: Path) -> Check:
    name = "Claude 项目 hooks"
    fix = "devkit upgrade"
    try:
        hooks = json.loads((root / ".claude/settings.json").read_text(encoding="utf-8")).get("hooks", {})
    except (OSError, ValueError, AttributeError):
        return Check(name, FAIL, ".claude/settings.json 缺失或无法解析", fix)

    def has(event: str, *needles: str) -> bool:
        for g in hooks.get(event, []) if isinstance(hooks, dict) else []:
            for h in g.get("hooks", []) if isinstance(g, dict) else []:
                cmd = str(h.get("command", "")) if isinstance(h, dict) else ""
                if all(n in cmd for n in needles):
                    return True
        return False

    bad = []
    if not has("SessionStart", "toolkit/scripts/session_brief.py"):
        bad.append("缺少调用 session_brief.py 的 SessionStart")
    if not has("PostToolUse", "toolkit/scripts/docs_lint.py", "--hook"):
        bad.append("缺少调用 docs_lint.py --hook 的 PostToolUse")
    if bad:
        return Check(name, FAIL, "；".join(bad), fix)
    return Check(name, OK, "SessionStart 与 PostToolUse 都已配置")


def check_runtime_copy(root: Path) -> Check:
    name = "运行时副本"
    report = vendor.check(root)
    if report.ok:
        return Check(name, OK, "toolkit/scripts/ 与包内一致")
    parts = [f"缺失 {n}" for n in report.missing] + [f"过期 {n}" for n in report.differ]
    return Check(name, FAIL, "；".join(parts), "devkit vendor")


def check_adapters(root: Path) -> Check:
    name = "适配文件"
    if not (root / "toolkit/agents.toml").is_file():
        return Check(name, WARN, "没有 toolkit/agents.toml，无法检查适配文件", "devkit upgrade")
    from devkit.runtime import gen_adapters

    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            code = gen_adapters.main(["--root", str(root), "--check"])
    except Exception as e:  # 源文件损坏时给出可读的失败而不是崩溃
        return Check(name, FAIL, f"检查出错：{e}", "devkit gen")
    if code == 0:
        return Check(name, OK, "生成物是最新的")
    first = next((ln.strip() for ln in buf.getvalue().splitlines() if ln.strip()), "生成物不是最新的")
    return Check(name, FAIL, first, "devkit gen")


def _ver(text: str) -> tuple[int, ...]:
    return tuple(int(n) for n in re.findall(r"\d+", text.split(".dev")[0])[:4])


def check_manifest(root: Path, installed: str) -> Check:
    name = "项目清单"
    fix = "devkit upgrade"
    try:
        have = str(json.loads((root / MANIFEST).read_text(encoding="utf-8"))["devkit_version"])
    except (OSError, ValueError, KeyError, TypeError):
        # 没有清单说明项目不是由 devkit 创建或接入的，升级无从做起，应先接入
        return Check(name, WARN, f"没有可读的 {MANIFEST}", f"devkit adopt {root} --name <项目名>")
    if _ver(have) < _ver(installed):
        return Check(name, WARN, f"清单记录的 devkit {have} 低于已装的 {installed}", fix)
    return Check(name, OK, f"清单版本 {have}")


def run_checks(
    root: Path,
    home: Path,
    *,
    python_probe: Callable[[], tuple[int, ...] | None] = probe_python3,
    installed_version: str = __version__,
) -> list[Check]:
    """按固定顺序运行全部检查；python_probe 与 installed_version 供测试注入。"""
    root, home = Path(root), Path(home)
    checks = [check_python3(python_probe), *check_git(root), *check_uv(root), *check_lang_python(root)]
    checks += check_lang_node(root)
    checks += [
        check_claude_hooks(root),
        check_hooks(root, home),
        check_trust(home),
        check_agents(root, home),
        check_runtime_copy(root),
        check_adapters(root),
        check_manifest(root, installed_version),
        check_names(root, home),
        check_optional_tools(),
    ]
    return checks
