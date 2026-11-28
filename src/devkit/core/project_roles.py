"""Explicit ownership of native Codex roles and inspection of the active configuration layers."""

import asyncio
import hashlib
import json
import os
import tomllib
from pathlib import Path

from devkit.core import manifest
from devkit.core.codex_skills import read_host
from devkit.core.update_regions import checkout_identity, require_local_writer
from devkit.runtime import atomic_files, brownfield_gate, gen_adapters_build
from devkit.runtime.region_lock import directory_lock, region_lock

ROLE_CLASS = "project-role"
GENERATED = "toolkit/generated/codex-agents"
PROJECT = ".codex/agents"


def host_env(home=None):
    env = os.environ.copy()
    if home is not None:
        env.update(HOME=str(home), CODEX_HOME=str(Path(home) / ".codex"))
    elif not env.get("CODEX_HOME"):
        env["CODEX_HOME"] = str(Path.home() / ".codex")
    return env


def state(root, *, home=None, skills=False):
    env = host_env(home)
    config, listing = asyncio.run(read_host(root, env=env, skills=skills))
    layers = config.get("layers")
    if not isinstance(layers, list) or not any(
        layer["name"].get("type") == "user"
        and Path(layer["name"]["file"]).parent.resolve() == Path(env["CODEX_HOME"]).resolve()
        for layer in layers
    ):
        raise ValueError("宿主未确认有效用户配置层，暂缓使用 Kit 角色")
    return config, listing


def _folder(layer):
    name = layer["name"]
    if "dotCodexFolder" in name:
        return Path(name["dotCodexFolder"])
    return Path(name["file"]).parent if "file" in name else None


def trusted(root, config):
    for layer in config["layers"]:
        if _folder(layer) == root / ".codex":
            return not layer.get("disabledReason")
    return config["config"].get("projects", {}).get(str(root), {}).get("trust_level") == "trusted"


def role_sources(config, names):
    found = {name: [] for name in names}
    for layer in config["layers"]:
        if layer.get("disabledReason"):
            continue
        declared = layer["config"].get("agents", {})
        if found.keys() & declared.keys():
            raise ValueError("存在显式同名 agents 配置，需核对 config_file 和实际来源后再使用")
        folder = _folder(layer)
        if not folder:
            continue
        seen = set()
        for path in sorted((folder / "agents").rglob("*.toml")):
            data = tomllib.loads(path.read_text())
            name = data.get("name", path.stem)
            if name not in found:
                continue
            if name in seen:
                raise ValueError(f"同一配置层重复定义 {name}，请核对 {folder}")
            seen.add(name)
            found[name].append((path, data))
    return found


def expected(root):
    return {p.stem: p.read_bytes() for p in sorted((root / GENERATED).glob("devkit-*.toml"))}


def verified_roles(root):
    wanted = expected(root)
    toolkit = root / "toolkit"
    generated, errors = gen_adapters_build.build(gen_adapters_build.load_config(toolkit), toolkit)
    calculated = {
        rel.stem: value
        for rel, value in generated.items()
        if rel.parent == Path(GENERATED) and rel.match("devkit-*.toml")
    }
    if errors or wanted != calculated:
        raise ValueError("项目生成角色与登记规则不一致；先核对 gen --check")
    return wanted


def effective(root, config):
    wanted = verified_roles(root)
    files = json.loads((root / manifest.MANIFEST).read_text()).get("files", {})
    owned = {Path(rel).stem for rel, rec in files.items() if manifest.owned_role(rel, rec)}
    catalog = gen_adapters_build.load_config(root / "toolkit").get("subagents", {})
    retired = owned | {"devkit-" + name for name, item in catalog.items() if item.get("source") == "devkit"}
    retired -= wanted.keys()
    sources = role_sources(config, wanted.keys() | retired)
    details, issues = [], []
    for name in sorted(retired):
        if sources[name]:
            issues.append(f"已停用角色 {name} 仍可从 {sources[name][0][0]} 加载，请在实际宿主核对")

    for name, raw in wanted.items():
        rows = sources[name]
        project = root / PROJECT / (name + ".toml")
        registered = files.get(project.relative_to(root).as_posix(), {}).get("class") == ROLE_CLASS
        if not rows:
            issues.append(f"{name} 未加载")
            continue
        selected = rows[0][0]
        merged = {}
        for _, data in reversed(rows):
            merged.update(data)
        if merged != tomllib.loads(raw.decode()):
            issues.append(f"{name} 的有效规程、模型或继承字段不匹配（{selected}）")
        if (registered or project.exists()) and (selected != project or not trusted(root, config)):
            issues.append(f"{name} 未从受信任的项目加载，实际 {selected}")
        details.append(
            f"{name}={selected} [{merged.get('model', '继承')}/{merged.get('model_reasoning_effort', '继承')}]"
        )
    return details, issues


def adopt(root, home, apply):
    with region_lock(root) if (root / ".git").exists() else directory_lock(root):
        from devkit.core.upgrade_plan import check_writer_version

        check_writer_version(root)
        config, _ = state(root, home=home)
        if not trusted(root, config):
            raise ValueError("宿主未确认信任该项目；项目角色可能回落到用户层，暂停采用")
        identity = checkout_identity(root)
        if apply:
            require_local_writer(identity)
        mf = manifest.project_path(root, manifest.MANIFEST)
        data = json.loads(mf.read_text())
        files = data["files"]
        wanted = verified_roles(root)
        if not wanted:
            raise ValueError("未生成角色，请先检查 devkit gen")
        sources = role_sources(config, wanted)
        writes, lines = [], []
        for name, raw in wanted.items():
            rel = f"{PROJECT}/{name}.toml"
            path = manifest.project_path(root, rel)
            old = path.read_bytes() if path.exists() else None
            rec = files.get(rel, {})
            if rec.get("class") == ROLE_CLASS:
                if old is None or hashlib.sha256(old).hexdigest() != rec.get("sha256"):
                    lines.append(f"保留已删除或手改的项目角色 {path}")
                    continue
            elif old is not None or rec:
                raise ValueError(f"保留已有项目文件或记录 {rel}，请先核对所有权")
            candidate = tomllib.loads(raw.decode())
            for source, fields in sources[name]:
                if source == path:
                    continue
                if source.is_relative_to(path.parent) or fields.keys() - candidate.keys():
                    raise ValueError(f"同名角色含额外字段或冲突路径 {source}，先核对继承与定制")
                if fields != candidate:
                    delta = sorted(k for k in fields if fields[k] != candidate.get(k))
                    lines.append(f"项目选择将遮蔽 {source} 的 {', '.join(delta)}，原文件保留")
            if old == raw:
                continue
            writes.append((path, old, raw))
            files[rel] = {"class": ROLE_CLASS, "sha256": hashlib.sha256(raw).hexdigest()}
            lines.append(f"项目角色 {path}")
        if apply and writes:
            if checkout_identity(root) != identity:
                raise ValueError("工作树在检查后变化，重新预览项目角色")
            completed = []
            try:
                for path, old, raw in writes:
                    if (path.read_bytes() if path.exists() else None) != old:
                        raise ValueError(f"角色已变化，请重新预览 {path}")
                    path.parent.mkdir(parents=True, exist_ok=True)
                    atomic_files.atomic(path, raw.decode())
                    completed.append((path, old, raw))
                brownfield_gate.save(mf, data)
            except (OSError, ValueError):
                for path, old, raw in reversed(completed):
                    if path.read_bytes() == raw:
                        if old is None:
                            path.unlink()
                        else:
                            atomic_files.atomic(path, old.decode())
                raise
        return lines or ["项目角色已是目标内容"]
