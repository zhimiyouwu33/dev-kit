"""devkit doctor 的检查编排（需求 K4）。"""

from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
from collections.abc import Callable
from pathlib import Path

from devkit import __version__
from devkit.core import project_program, project_roles, vendor
from devkit.core.doctor_codex import check_hooks, check_trust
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
from devkit.core.upgrade_plan import effective_version
from devkit.migrations import version_key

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


def check_manifest(root: Path, installed: str) -> Check:
    name = "项目清单"
    try:
        data = json.loads((root / MANIFEST).read_text())
        have = effective_version(data)
        source = data.get("update_source") or "未知"
        old, target = version_key(have), version_key(installed)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return Check(name, WARN, f"项目模板版本未知：{exc}", "核对 .devkit/manifest.json 和项目来源")
    detail = f"模板 {have}，实际 CLI {installed}，清单登记来源 {source}"
    if old > target:
        return Check(name, FAIL, detail + "；CLI 过旧，停止写入", "使用经核验的项目专用入口")
    if old < target:
        return Check(name, WARN, detail + "；模板较旧", "devkit upgrade --dry-run")
    return Check(name, OK, detail)


def check_program():
    expected = Path(sys.prefix) / "bin/devkit"
    selected = shutil.which("devkit")
    source = project_program.current_source()
    detail = f"解释器 {sys.executable}，本槽 {expected}，PATH {selected or '无'}，程序来源 {source or '未知'}"
    if not selected or Path(selected).resolve() != expected.resolve():
        return Check("CLI 安装身份", FAIL, detail, "检查 PATH 或使用项目启动脚本")
    if source is None:
        return Check("CLI 安装身份", WARN, detail, "核对原 wheel 摘要、固定提交与实际安装内容")
    return Check("CLI 安装身份", OK, detail)


def host_checks(root, home, codex, explicit_home):
    listing = None
    try:
        config, listing = project_roles.state(root, home=explicit_home, skills=True)
        details, problems = project_roles.effective(root, config)
        if problems:
            roles = Check(
                "Codex 子 Agent", FAIL, "；".join(problems), "核对项目角色、信任和手改；devkit gen --project-roles 预览"
            )
        else:
            roles = Check("Codex 子 Agent", OK, f"宿主配置层 {codex}；" + "；".join(details) + "；实际派发需新会话")
    except (OSError, KeyError, ValueError, TypeError, TimeoutError) as exc:
        roles = Check(
            "Codex 子 Agent", FAIL, f"{codex} 有效角色未知：{exc}", "核对 CODEX_HOME 与项目的受信任配置，暂缓角色验收"
        )
    return roles, check_names(root, home, codex, listing)


def run_checks(
    root: Path,
    home: Path,
    *,
    python_probe: Callable[[], tuple[int, ...] | None] = probe_python3,
    installed_version: str = __version__,
    explicit_home: Path | None = None,
) -> list[Check]:
    """按固定顺序运行全部检查；python_probe 与 installed_version 供测试注入。"""
    root, home = Path(root), Path(home)
    checks = [check_python3(python_probe), *check_git(root), *check_uv(root), *check_lang_python(root)]
    checks += check_lang_node(root)
    codex = Path(project_roles.host_env(explicit_home)["CODEX_HOME"])
    roles, names = host_checks(root, home, codex, explicit_home)
    checks += [
        check_claude_hooks(root),
        check_hooks(root, home, codex),
        check_trust(home, codex),
        roles,
        check_program(),
        check_runtime_copy(root),
        check_adapters(root),
        check_manifest(root, installed_version),
        names,
        check_optional_tools(),
    ]
    direction = next(check for check in checks if check.name == "项目清单")
    if direction.status == FAIL:
        for check in checks:
            if check.name in {"运行时副本", "适配文件", "Claude 项目 hooks"} and check.status != OK:
                check.fix = "先切换到与项目匹配的专用 CLI，再检查该项"
    return checks
