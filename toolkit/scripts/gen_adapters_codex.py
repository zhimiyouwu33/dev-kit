"""Codex 侧生成物：用户级子 Agent 的 toml 与 hooks 定义（由 gen_adapters 调用）。"""

from __future__ import annotations

import json
from pathlib import Path

PREFIX = "devkit-"
AGENT_MARKER = "devkit-agent-form="
AGENT_FIRST_LINE = "# devkit-agent-form=1 由 devkit gen 生成"

# 已被用户信任的 hook 定义：键、值、顺序都不能变，否则 Codex 要求重新信任（trusted_hash）。
_SESSION_CMD = (
    ": devkit-hook-form=1; top=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; "
    '[ -f "$top/toolkit/scripts/session_brief.py" ] || exit 0; '
    'exec python3 "$top/toolkit/scripts/session_brief.py"'
)
_LINT_CMD = (
    ": devkit-hook-form=1; top=$(git rev-parse --show-toplevel 2>/dev/null) || exit 0; "
    '[ -f "$top/toolkit/scripts/docs_lint.py" ] || exit 0; '
    'exec python3 "$top/toolkit/scripts/docs_lint.py" --hook'
)
CODEX_HOOKS = {
    "SessionStart": [
        {"hooks": [{"type": "command", "timeout": 10, "statusMessage": "devkit 会话简报", "command": _SESSION_CMD}]}
    ],
    "PostToolUse": [
        {
            "hooks": [{"type": "command", "timeout": 30, "statusMessage": "devkit 文档检查", "command": _LINT_CMD}],
            "matcher": "apply_patch|Bash",
        }
    ],
}
HOOKS_PATH = Path("toolkit/generated/codex-hooks.json")


def hooks_bytes() -> bytes:
    return (json.dumps(CODEX_HOOKS, ensure_ascii=False, indent=2) + "\n").encode()


def toml_multiline(text: str) -> str:
    """TOML 多行基本字符串（含首尾分隔符）。"""
    body = text.replace("\\", "\\\\").replace('"""', '""\\"')
    if body.endswith('"'):
        body = body[:-1] + '\\"'
    return '"""\n' + body + '"""'


OPENAI_YAML = "policy:\n  allow_implicit_invocation: false\n"  # 只许手动的技能：Codex 不做隐式调用
OPENAI_YAML_REL = Path("agents/openai.yaml")


def agent_toml(name: str, description: str, effort: str, model: str, instructions: str) -> bytes:
    lines = [
        AGENT_FIRST_LINE,
        f"name = {json.dumps(name, ensure_ascii=False)}",
        f"description = {json.dumps(description, ensure_ascii=False)}",
    ]
    if effort:
        lines.append(f"model_reasoning_effort = {json.dumps(effort)}")
    if model:
        lines.append(f"model = {json.dumps(model, ensure_ascii=False)}")
    lines.append(f"developer_instructions = {toml_multiline(instructions)}")
    return ("\n".join(lines) + "\n").encode()
