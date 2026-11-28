"""Ask the native Codex host which skill copies it sees and produce a one-session override."""

import asyncio
import json
from pathlib import Path

from devkit.runtime import gen_adapters_build, gen_adapters_doc, upstream_skills


async def read_host(root, *, env=None, skills=True):
    proc = await asyncio.create_subprocess_exec(
        "codex",
        "app-server",
        "--stdio",
        cwd=root,
        env=env,
        limit=8 * 1024 * 1024,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )

    async def request(identifier, method, params):
        proc.stdin.write((json.dumps({"id": identifier, "method": method, "params": params}) + "\n").encode())
        await proc.stdin.drain()
        while line := await proc.stdout.readline():
            message = json.loads(line)
            if message.get("id") == identifier:
                if "error" in message:
                    raise ValueError(f"Codex 无法读取 {method}")
                return message["result"]
        raise ValueError("Codex 未返回技能配置")

    try:
        async with asyncio.timeout(20):
            await request(1, "initialize", {"clientInfo": {"name": "devkit", "version": "1"}, "capabilities": {}})
            proc.stdin.write(b'{"method":"initialized"}\n')
            config = await request(2, "config/read", {"cwd": str(root), "includeLayers": True})
            if not skills:
                return config, []
            listing = await request(3, "skills/list", {"cwds": [str(root)], "forceReload": True})
            return config, listing["data"][0]["skills"]
    finally:
        if proc.returncode is None:
            proc.kill()
        await proc.wait()


def scoped_config(selected, records, listing, exclude_paths=()):
    """Preserve all unrelated host decisions and bind matching names to the selected paths."""
    paths = {}
    for skill in listing:
        if skill["name"] in selected:
            paths[skill["path"]] = skill["path"] == selected[skill["name"]]
    if any(not paths.get(path) for path in selected.values()):
        raise ValueError("宿主尚未发现选定的项目技能路径，请先核对安装、工作区和宿主版本")
    known = {skill["path"] for skill in listing}
    for path in exclude_paths:
        if path not in known:
            raise ValueError(f"宿主未发现指定冲突路径：{path}")
        if path in selected.values():
            raise ValueError(f"选定的项目技能不能同时屏蔽：{path}")
        paths[path] = False
    config = [row for row in records if row.get("path") not in paths]
    config.extend({"path": path, "enabled": enabled} for path, enabled in sorted(paths.items()))
    rendered = []
    for row in config:
        if set(row) - {"path", "name", "enabled"} or not all(isinstance(v, (str, bool)) for v in row.values()):
            raise ValueError("当前宿主使用未识别的技能设置，无法完整保留")
        rendered.append("{" + ",".join(k + "=" + json.dumps(v, ensure_ascii=False) for k, v in row.items()) + "}")
    return "skills.config=[" + ",".join(rendered) + "]"


def config_for(root: Path, names: list[str], exclude_paths=()):
    if not names and not exclude_paths:
        raise ValueError("请指定项目专业技能或本会话需屏蔽的冲突路径")
    registry = gen_adapters_build.load_config(root / "toolkit")
    config, listing = asyncio.run(read_host(root))
    return project_config(root, registry, config, listing, names, exclude_paths, defaults=False)


def _verify_selected(root, registry, selected):
    expected_native = None
    for name in selected:
        directory = Path(".agents/skills") / name
        if upstream_skills.is_upstream(registry["skills"].get(name, {})):
            owned, intact = upstream_skills.inspect(root, directory)
            if not owned or not intact:
                raise ValueError(f"项目技能需要核对或重新生成：{directory}")
            expected = upstream_skills.bundle(root / "toolkit", name, registry["skills"][name])
        else:
            if expected_native is None:
                expected_native, issues = gen_adapters_build.build(registry, root / "toolkit")
                if issues:
                    raise ValueError("项目技能生成配置需核对：" + "；".join(issues))
            expected = expected_native
        wanted = {rel: data for rel, data in expected.items() if rel.is_relative_to(directory)}
        folder = root / directory
        files = list(folder.rglob("*"))
        if (
            not wanted
            or folder.resolve() != folder
            or any(f.is_symlink() for f in files)
            or {f.relative_to(root) for f in files if f.is_file()} != wanted.keys()
            or any((root / rel).read_bytes() != raw for rel, raw in wanted.items())
        ):
            raise ValueError(f"项目技能与登记内容不一致：{directory}")


def project_config(root, registry, config, listing, names=(), exclude_paths=(), *, defaults=True):
    """Apply confirmed project choices to the already inspected host, for one launch."""
    entries = registry["skills"]
    settings = config["config"].get("skills")
    records = [] if settings is None else settings.get("config", [])
    selected = {}
    excluded = set(exclude_paths)
    verify_manual = set()
    for name in names:
        entry = entries.get(name, {})
        if (
            name not in upstream_skills.NAMES
            or not upstream_skills.is_upstream(entry)
            or not gen_adapters_doc.is_enabled(entry)
        ):
            raise ValueError(f"项目未启用收录的专业技能 {name}")
        selected[name] = str(root / ".agents/skills" / name / "SKILL.md")
    if defaults:
        configured = registry.get("codex_selection", {}).get("exclude_paths", [])
        if not isinstance(configured, list) or not all(isinstance(p, str) for p in configured):
            raise ValueError("codex_selection.exclude_paths 需要逐项列出已确认的外部技能路径")
        known = {row["path"] for row in listing}
        for item in configured:
            path = Path(item).expanduser()
            if not path.is_absolute() or path.name != "SKILL.md" or path.resolve().is_relative_to(root):
                raise ValueError(f"常设排除须指向项目外的绝对 SKILL.md 路径：{item}")
            if str(path.resolve()) in known:
                excluded.add(str(path.resolve()))
            elif str(path) in known:
                excluded.add(str(path))
        for key, entry in entries.items():
            name = gen_adapters_doc.out_name(key, entry)
            project = str(root / ".agents/skills" / name / "SKILL.md")
            foreign = {row["path"] for row in listing if row["name"] == name and row["path"] != project}
            if not gen_adapters_doc.is_enabled(entry):
                excluded.update(foreign)
                if project in known:
                    excluded.add(project)
                continue
            if not foreign:
                if project in known and entry.get("invoke") == "manual":
                    verify_manual.add(name)
                continue
            # Keep explicit host opt-outs on an ordinary launch, even when the fallback is global.
            disabled = any(
                row.get("enabled") is False and (row.get("path") == project or row.get("name") == name)
                for row in records
            )
            if disabled and name not in names:
                excluded.update(foreign)
                if project in known:
                    excluded.add(project)
            else:
                selected[name] = project
    _verify_selected(root, registry, verify_manual | selected.keys())
    if not selected and not excluded:
        return None
    return scoped_config(selected, records, listing, excluded)
