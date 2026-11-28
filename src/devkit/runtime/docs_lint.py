#!/usr/bin/env python3
"""文档与命名检查。只用标准库。

用法：
  python3 toolkit/scripts/docs_lint.py              检查整个仓库，有错误时退出码 1
  python3 toolkit/scripts/docs_lint.py --hook       Shell 附加诊断，直接编辑出错时退出 2
  python3 toolkit/scripts/docs_lint.py --strict     警告也算失败
  python3 toolkit/scripts/docs_lint.py --placeholders  同时报告未替换的 {{...}} 占位符
  python3 toolkit/scripts/docs_lint.py --mermaid    用 mmdc 校验 .mmd 语法（需要已安装 mmdc，较慢）

规则编号：
  N 命名  I 索引  T 结构  S 风格  C 入口文件  P 占位符  M Mermaid
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

try:
    from . import intake_paths, intake_queue
    from .lint_files import FileChecks
    from .lint_index import IndexChecks
    from .lint_nodes import NodeChecks
    from .lint_rules import Issue
    from .lint_walk import WalkMixin
except ImportError:
    import intake_paths
    import intake_queue
    from lint_files import FileChecks
    from lint_index import IndexChecks
    from lint_nodes import NodeChecks
    from lint_rules import Issue
    from lint_walk import WalkMixin


class Linter(WalkMixin, NodeChecks, FileChecks, IndexChecks):
    def __init__(self, root: Path, placeholders: bool, mermaid: bool):
        self.root = root.resolve()
        self.private_directories = intake_paths.private_directories(self.root)
        self.check_placeholders = placeholders
        self.check_mermaid = mermaid
        self.issues: list[Issue] = []

    # ---------- 入口 ----------
    def run(self) -> list[Issue]:
        nodes = self.find_nodes()
        self.check_names()
        self.check_nodes(nodes)
        self.check_files()
        self.check_indexes(nodes)
        order = {"E": 0, "W": 1}
        self.issues.sort(key=lambda i: (order[i.level], i.code, i.path))
        return self.issues


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--hook", action="store_true", help="hook 模式：Shell 回传诊断，直接编辑出错时退出 2")
    ap.add_argument("--strict", action="store_true", help="警告也算失败")
    ap.add_argument("--placeholders", action="store_true", help="报告未替换的 {{...}} 占位符")
    ap.add_argument("--mermaid", action="store_true", help="用 mmdc 校验 .mmd")
    a = ap.parse_args(argv)

    issues = Linter(Path(a.root), a.placeholders, a.mermaid).run()
    errors = [i for i in issues if i.level == "E"]
    warns = [i for i in issues if i.level == "W"]

    if a.hook:
        try:
            event = json.load(sys.stdin) if not sys.stdin.isatty() else None
        except (ValueError, OSError):
            event = None
        event = event if isinstance(event, dict) else {}
        tool = event.get("tool_name")
        shell = isinstance(tool, str) and tool in {"Bash", "exec_command", "functions.exec_command"}
        notice = ""
        if shell or tool in ("apply_patch", "Write", "Edit", "MultiEdit"):
            root = Path(a.root).resolve()
            cwd = event.get("cwd")
            notice = intake_queue.hook_notice(Path(cwd).resolve() if isinstance(cwd, str) else root, root)
        if errors:
            lines = ["文档检查未通过（见 docs/NAMING.md、docs/STYLE.md）：", *(f"  {i}" for i in errors[:20])]
            if len(errors) > 20:
                lines.append(f"  ……还有 {len(errors) - 20} 条")
            message = "\n".join(lines)
            if shell:
                context = {
                    "hookEventName": "PostToolUse",
                    "additionalContext": "\n".join(filter(None, (message, notice))),
                }
                print(json.dumps({"hookSpecificOutput": context}, ensure_ascii=False))
                return 0
            print(message, file=sys.stderr)
            return 2
        if notice:
            context = {"hookEventName": "PostToolUse", "additionalContext": notice}
            print(json.dumps({"hookSpecificOutput": context}, ensure_ascii=False))
        return 0

    for i in issues:
        print(i)
    print(f"\n错误 {len(errors)}，警告 {len(warns)}")
    if errors or (a.strict and warns):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
