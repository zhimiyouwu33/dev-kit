"""Ask the native Codex host which skill copies it sees and produce a one-session override."""

import asyncio
import json
import tomllib
from pathlib import Path

from devkit.runtime import upstream_skills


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
    entries = tomllib.loads((root / "toolkit/agents.toml").read_text())["skills"]
    selected = {}
    for name in names:
        entry = entries.get(name, {})
        if (
            name not in upstream_skills.NAMES
            or not upstream_skills.is_upstream(entry)
            or not entry.get("enabled", True)
        ):
            raise ValueError(f"项目未启用收录的专业技能 {name}")
        directory = Path(".agents/skills") / name
        owned, intact = upstream_skills.inspect(root, directory)
        if not owned or not intact:
            raise ValueError(f"项目技能需要核对或重新生成：{directory}")
        expected = upstream_skills.bundle(root / "toolkit", name, entry)
        if any((root / path).read_bytes() != data for path, data in expected.items() if path.is_relative_to(directory)):
            raise ValueError(f"项目技能与固定上游不一致：{directory}")
        selected[name] = str(root / directory / "SKILL.md")
    config, listing = asyncio.run(read_host(root))
    settings = config["config"].get("skills")
    records = [] if settings is None else settings.get("config", [])
    return scoped_config(selected, records, listing, exclude_paths)
