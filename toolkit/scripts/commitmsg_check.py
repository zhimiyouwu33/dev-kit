#!/usr/bin/env python3
"""校验提交信息首行（docs/NAMING.md 的 Git 一节）。

格式：`type(scope): subject` 或 `type: subject`。
type 取 feat fix docs refactor test chore build ci revert merge；
scope 只允许小写字母、数字、短横线与斜杠；git 自动生成的 `Merge ...`、`fixup!`、`squash!` 放行。

用法：python3 commitmsg_check.py <消息文件>    不合格把原因写 stderr，退出码 1。只用标准库。
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

TYPES = ("feat", "fix", "docs", "refactor", "test", "chore", "build", "ci", "revert", "merge")
LINE_RE = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[^()]*)\))?: (?P<subject>.*)$")
SCOPE_RE = re.compile(r"^[a-z0-9][a-z0-9/-]*$")
AUTO_PREFIXES = ("Merge ", "fixup! ", "squash! ")


def check_subject_line(line: str) -> str | None:
    """返回不合格原因；合格返回 None。"""
    if line.startswith(AUTO_PREFIXES):
        return None
    m = LINE_RE.match(line)
    if not m:
        return "首行格式应为 `type(scope): subject` 或 `type: subject`（冒号后有一个空格）"
    if m["type"] not in TYPES:
        return f"type `{m['type']}` 不在允许范围：{' '.join(TYPES)}"
    if m["scope"] is not None and not SCOPE_RE.match(m["scope"]):
        return f"scope `{m['scope']}` 只能含小写字母、数字、短横线与斜杠"
    if not m["subject"].strip():
        return "subject 不能为空"
    return None


def first_line(message: str) -> str:
    """取消息里第一条非注释、非空行（git 会剔除 # 开头的注释行）。"""
    for line in message.splitlines():
        if line.strip() and not line.startswith("#"):
            return line.rstrip()
    return ""


def check_message(message: str) -> str | None:
    line = first_line(message)
    if not line:
        return "提交信息为空"
    return check_subject_line(line)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("用法：commitmsg_check.py <消息文件>", file=sys.stderr)
        return 2
    reason = check_message(Path(args[0]).read_text(encoding="utf-8"))
    if reason:
        print(f"提交信息不合格：{reason}", file=sys.stderr)
        print("示例：feat(domains/billing): add csv export", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
