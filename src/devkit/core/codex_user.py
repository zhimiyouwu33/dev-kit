"""Safely merge Codex user hooks and role files with their last installed, project-owned baseline."""

import hashlib
import json
import shutil
import tempfile
from pathlib import Path

from devkit.runtime.brownfield_gate import save

HOOK_MARK = "devkit-hook-form="
AGENT_MARK = "devkit-agent-form="


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _is_devkit_group(group):
    hooks = group.get("hooks", []) if isinstance(group, dict) else []
    return isinstance(hooks, list) and any(
        isinstance(h, dict) and HOOK_MARK in str(h.get("command", "")) for h in hooks
    )


def _protected(path, home):
    if path.resolve() != home.resolve() / path.relative_to(home):
        raise ValueError(f"用户配置经过符号链接，请人工核对 {path}")


def install_user(
    project_root: Path, home: Path, apply: bool, *, owner_root=None, existing_only=False, codex_home=None
) -> list[str]:
    project_root, home = Path(project_root), Path(home)
    codex = Path(codex_home) if codex_home else home / ".codex"
    if not codex.is_absolute():
        codex = codex.absolute()
    home = codex.parent
    receipt = codex / "devkit-install.json"
    _protected(receipt, home)
    original = json.loads(receipt.read_text()) if receipt.exists() else {}
    claims = dict(original)
    owner = str(Path(owner_root or project_root).resolve())
    actions = []
    writes = {}
    target = codex / "hooks.json"
    _protected(target, home)
    source = project_root / "toolkit/generated/codex-hooks.json"
    if source.is_file() and (target.exists() or not existing_only):
        wanted = json.loads(source.read_text())
        before = target.read_bytes() if target.exists() else None
        doc = json.loads(before) if before else {"hooks": {}}
        if not isinstance(doc, dict) or not isinstance(doc.setdefault("hooks", {}), dict):
            raise ValueError(f"{target} 的 hooks 结构无效，请核对后重试")
        changed = False
        for event, groups in wanted.items():
            arr = doc["hooks"].get(event, [])
            if not isinstance(arr, list):
                raise ValueError(f"{target} 的 {event} 不是数组")
            matches = [i for i, group in enumerate(arr) if _is_devkit_group(group)]
            if len(groups) != 1 or len(matches) > 1:
                actions.append(f"保留定制 hook {event}")
                continue
            current = arr[matches[0]] if matches else None
            key = "hooks/" + event

            def identity(group):
                return _hash(json.dumps(group, sort_keys=True).encode())

            if current == groups[0]:
                continue
            if current is None and (existing_only or key in claims):
                actions.append(f"保留已删除、禁用或未登记的 hook {event}")
                continue
            if current is not None and claims.get(key) != [owner, identity(current)]:
                actions.append(f"保留定制或其他项目 hook {event}")
                continue
            if matches:
                arr[matches[0]] = groups[0]
            else:
                arr.append(groups[0])
            changed = True
            doc["hooks"][event] = arr
            claims[key] = [owner, identity(groups[0])]
            actions.append(f"更新 hook {event}")
        if changed:
            writes[target] = (before, (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode())
    for src in sorted((project_root / "toolkit/generated/codex-agents").glob("devkit-*.toml")):
        path = codex / "agents" / src.name
        _protected(path, home)
        if (existing_only or src.name in claims) and not path.exists():
            continue
        before = path.read_bytes() if path.exists() else None
        after = src.read_bytes()
        if before == after:
            continue
        if before is not None and claims.get(src.name) != [owner, _hash(before)]:
            actions.append(f"保留定制或其他项目子 Agent {path}")
            continue
        writes[path] = (before, after)
        claims[src.name] = [owner, _hash(after)]
        actions.append(f"更新子 Agent {path}")
    if apply and writes:
        for path, (before, after) in writes.items():
            if (path.read_bytes() if path.exists() else None) != before:
                raise ValueError(f"确认后用户配置变化：{path}")
            path.parent.mkdir(parents=True, exist_ok=True)
            if before is not None:
                with tempfile.NamedTemporaryFile(
                    dir=path.parent, prefix=path.name + ".", suffix="-devkit.bak", delete=False
                ) as backup:
                    backup.write(before)
            with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
                stream.write(after)
            staged = Path(stream.name)
            if path.exists():
                shutil.copymode(path, staged)
            staged.replace(path)
        save(receipt, claims)
    return actions
