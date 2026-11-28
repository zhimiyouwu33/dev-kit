"""doctor 的 Codex 用户级检查：hooks、信任登记、子 Agent。"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from devkit.core.codex_user import HOOK_MARK, _is_devkit_group
from devkit.core.doctor_types import FAIL, OK, WARN, Check

INSTALL = "devkit gen --install-user --yes"
TRUST_HINT = "在 Codex 里运行 /hooks，信任 devkit 会话简报与 devkit 文档检查"
EVENT_KEYS = {"SessionStart": "session_start", "PostToolUse": "post_tool_use"}


def _load(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _user_groups(home: Path, codex=None) -> dict | None:
    f = (codex or home / ".codex") / "hooks.json"
    try:
        data = _load(f)
    except (OSError, ValueError):
        return None
    hooks = data.get("hooks") if isinstance(data, dict) else None
    return hooks if isinstance(hooks, dict) else None


def _devkit_index(arr: object) -> int | None:
    if not isinstance(arr, list):
        return None
    return next((i for i, g in enumerate(arr) if _is_devkit_group(g)), None)


def check_hooks(root: Path, home: Path, codex=None) -> Check:
    name = "Codex 用户级 hooks"
    try:
        wanted = _load(root / "toolkit/generated/codex-hooks.json")
    except (OSError, ValueError):
        return Check(name, WARN, "项目里没有可读的 toolkit/generated/codex-hooks.json，无法比对", "devkit gen")
    user = _user_groups(home, codex)
    if user is None:
        return Check(
            name, FAIL, f'{codex or home / ".codex"}/hooks.json 缺失或结构不对（应为 {{"hooks": {{...}}}}）', INSTALL
        )
    bad = []
    for event, groups in wanted.items():
        arr = user.get(event)
        idx = _devkit_index(arr)
        if idx is None:
            bad.append(f"{event} 缺失（含 {HOOK_MARK} 的组）")
        elif arr[idx] != groups[0]:
            bad.append(f"{event} 与项目生成的不一致")
    if bad:
        return Check(name, FAIL, "；".join(bad), INSTALL)
    return Check(name, OK, "与 toolkit/generated/codex-hooks.json 一致")


def _trust_keys(home: Path, codex=None) -> set[str] | None:
    try:
        data = tomllib.loads(((codex or home / ".codex") / "config.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return None
    state = data.get("hooks", {}).get("state", {})
    if not isinstance(state, dict):
        return set()
    return {k for k, v in state.items() if isinstance(v, dict) and v.get("trusted_hash")}


def check_trust(home: Path, codex=None) -> Check:
    name = "Codex hooks 信任"
    user = _user_groups(home, codex)
    if user is None:
        return Check(name, WARN, "hooks.json 不可用，无法判断信任登记", INSTALL)
    keys = _trust_keys(home, codex)
    path = str((codex or home / ".codex") / "hooks.json")
    missing = []
    for event, short in EVENT_KEYS.items():
        idx = _devkit_index(user.get(event))
        if idx is None:
            continue
        if keys is None or f"{path}:{short}:{idx}:0" not in keys:
            missing.append(short)
    if not missing:
        return Check(name, OK, "已登记信任（只能确认登记存在，无法校验哈希；hook 命令改动后需重新信任）")
    return Check(name, WARN, f"未登记信任：{', '.join(missing)}（未信任的用户级 hook 不运行）", TRUST_HINT)


def check_agents(root: Path, home: Path) -> Check:
    name = "Codex 子 Agent"
    src = root / "toolkit/generated/codex-agents"
    srcs = sorted(src.glob("devkit-*.toml")) if src.is_dir() else []
    if not srcs:
        return Check(name, OK, "项目没有生成 Codex 子 Agent，无需检查")
    bad = []
    for f in srcs:
        dst = home / ".codex" / "agents" / f.name
        if not dst.is_file():
            bad.append(f"{f.name} 缺失")
        elif dst.read_bytes() != f.read_bytes():
            bad.append(f"{f.name} 与项目生成的不同")
    if bad:
        return Check(name, FAIL, "；".join(bad), INSTALL)
    return Check(name, OK, f"{len(srcs)} 个与项目生成的一致")
