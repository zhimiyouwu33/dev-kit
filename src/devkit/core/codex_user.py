"""把 devkit 的 Codex 用户级配置（hooks 与子 Agent）安装到 <home>/.codex/。"""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

HOOK_MARK = "devkit-hook-form="
AGENT_MARK = "devkit-agent-form="


def _is_devkit_group(group: object) -> bool:
    hooks = group.get("hooks", []) if isinstance(group, dict) else []
    return any(isinstance(h, dict) and HOOK_MARK in str(h.get("command", "")) for h in hooks)


def _merge_hooks(existing: dict, wanted: dict, actions: list[str], label: str) -> bool:
    """按事件合并 wanted 到 existing（原地修改），返回是否有变化。"""
    changed = False
    for event, groups in wanted.items():
        arr = existing.get(event)
        if not isinstance(arr, list):
            arr = existing[event] = []
        for group in groups:
            idx = next((i for i, g in enumerate(arr) if _is_devkit_group(g)), None)
            if idx is None:
                arr.append(group)
                actions.append(f"追加 hook：{label} 的 {event}")
                changed = True
            elif arr[idx] != group:
                arr[idx] = group
                actions.append(f"替换 hook：{label} 的 {event}（原位）")
                changed = True
    return changed


def _install_hooks(project_root: Path, home: Path, apply: bool, actions: list[str]) -> None:
    wanted = json.loads((project_root / "toolkit/generated/codex-hooks.json").read_text(encoding="utf-8"))
    target = home / ".codex" / "hooks.json"
    label = str(target)
    if target.exists():
        existing = json.loads(target.read_text(encoding="utf-8"))
        if not isinstance(existing, dict) or not isinstance(existing.setdefault("hooks", {}), dict):
            raise ValueError(f'{target} 不是 {{"hooks": {{...}}}} 结构，不敢改动')
    else:
        existing = {"hooks": {}}
        actions.append(f"新建 {label}")
    sub: list[str] = []
    # Codex 的 hooks.json 形如 {"hooks": {"SessionStart": [...], ...}}，事件数组在 hooks 键下
    changed = _merge_hooks(existing["hooks"], wanted, sub, label)
    actions.extend(sub)
    if not (changed or not target.exists()):
        actions.append(f"hooks 已是最新：{label}")
        return
    if not apply:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        stamp = time.strftime("%Y%m%d-%H%M%S")
        shutil.copy2(target, target.with_name(f"hooks.json.{stamp}-devkit.bak"))
    target.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _install_agents(project_root: Path, home: Path, apply: bool, actions: list[str]) -> None:
    src_dir = project_root / "toolkit/generated/codex-agents"
    dst_dir = home / ".codex" / "agents"
    for src in sorted(src_dir.glob("devkit-*.toml")) if src_dir.is_dir() else []:
        dst = dst_dir / src.name
        if dst.exists():
            lines = dst.read_text(encoding="utf-8", errors="replace").splitlines()
            if not (lines and AGENT_MARK in lines[0]):
                actions.append(f"跳过子 Agent：{dst} 已存在且不是 devkit 生成的")
                continue
            if dst.read_bytes() == src.read_bytes():
                actions.append(f"子 Agent 已是最新：{dst}")
                continue
            actions.append(f"覆盖子 Agent：{dst}")
        else:
            actions.append(f"复制子 Agent：{dst}")
        if apply:
            dst_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)


def install_user(project_root: Path, home: Path, apply: bool) -> list[str]:
    """安装 hooks 与子 Agent 到 <home>/.codex/；apply=False 时只返回计划动作。"""
    actions: list[str] = []
    _install_hooks(Path(project_root), Path(home), apply, actions)
    _install_agents(Path(project_root), Path(home), apply, actions)
    return actions
