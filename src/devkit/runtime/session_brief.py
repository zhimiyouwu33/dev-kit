#!/usr/bin/env python3
"""会话开始时注入一份简短简报（SessionStart hook）。

作用：不依赖 Agent 自觉去读文档，由 hook 把最关键的几条规则和当前节点的进度直接放进上下文。
输出 JSON：{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "..."}}
找不到项目标记时什么都不输出。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

try:
    from . import dispatch_context, envcheck, intake_queue
except ImportError:
    import dispatch_context
    import envcheck  # type: ignore[no-redef]
    import intake_queue

MAX_CHARS = 3000
STATE_LINES = 30


def find_root(start: Path) -> Path | None:
    for d in [start, *start.parents]:
        if (d / "docs" / "INDEX.md").exists():
            return d
    return None


def find_node(start: Path, root: Path) -> Path | None:
    for d in [start, *start.parents]:
        if d == root.parent:
            break
        if (d / "spec" / "SPEC.md").exists() and (d / "memory").is_dir() and d != root:
            return d
    return None


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    cwd = os.getcwd()
    if argv[:1] == ["--root"] and len(argv) > 1:
        cwd = argv[1]  # 显式指定时不读 stdin（devkit brief --root）
    elif not sys.stdin.isatty():
        try:
            raw = sys.stdin.read()
            if raw.strip():
                cwd = json.loads(raw).get("cwd") or cwd
        except (json.JSONDecodeError, OSError):
            pass
    start = Path(cwd).resolve()
    root = find_root(start)
    if not root:
        return 0

    parts = [
        "【项目简报，由 hook 自动注入】",
        "- 路径和写域已知时直接查目标与适用约束。查找资料时用 docs/INDEX.md。",
        "- 已授权且契约覆盖的同区小修沿用当前工作或原票，记录改动和定向验证。",
        "- 新建文件或目录查 docs/NAMING.md。起草文档或调整结构、风格时参照 docs/STYLE.md。",
        "- 引入新库或框架先查 docs/tech-stack.md，未登记则用 devkit-select-tech。",
        "- 新需求或边界变化按 devkit-change-intake 交责任人确认。",
        "- 节点施工结束前更新 memory/STATE.md。提交前运行 python3 toolkit/scripts/docs_lint.py --strict。",
    ]
    if (root / "docs/engineering.md").is_file():
        parts.append("- 复杂任务、拆票和移交查 docs/engineering.md 的适用条目，已派发任务以固定提交为准。")
    if notice := intake_queue.hook_notice(start, root):
        parts.append(notice)
    inspect = "--inspect" in argv
    if inspect and (root / ".git").exists():

        def observed(*args):
            result = subprocess.run(["git", "--no-optional-locks", *args], cwd=root, capture_output=True, text=True)
            return result.stdout.strip() if not result.returncode else "未知"

        branch = observed("branch", "--show-current") or "游离"
        parts.append(f"现场工作树 {root}，分支 {branch}，HEAD {observed('rev-parse', 'HEAD')}。")
        parts.append("未提交路径：" + (observed("status", "--porcelain") or "无")[:500])
        parts.append("外部会话状态未知。项目目标查 README，当前进度查 docs/progress.md 或 memory/STATE.md。")
    node = find_node(start, root)
    assigned_node, brief = dispatch_context.recover(root)
    if assigned_node:
        node = root / "modules" / assigned_node
    if node:
        rel = node.relative_to(root).as_posix()
        parts.append(f"\n当前节点：{rel}。查 {rel}/AGENTS.md 和固定派发依据；新会话先只读，核实写权后施工。")
        state = node / "memory" / "STATE.md"
        if state.exists():
            lines = state.read_text(encoding="utf-8").splitlines()[:STATE_LINES]
            parts.append(f"\n{rel}/memory/STATE.md（前 {STATE_LINES} 行）：\n" + "\n".join(lines))
    else:
        parts.append("\n当前不在某个节点目录内。要施工某个节点，请进入对应的 worktree 或 modules/<节点>/。")

    if envcheck.env_status(root, timeout=5)[0] == "drift":
        parts.append("\n环境：与锁文件不一致，先运行 uv sync")
    text = "\n".join(parts)
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + "\n……（已截断）"
    if brief:
        text = brief + "\n" + text
    print(
        json.dumps(
            {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": text}}, ensure_ascii=False
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
