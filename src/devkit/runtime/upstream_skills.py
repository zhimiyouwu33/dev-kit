"""Install intact upstream skill bundles and identify directories previously installed by Kit."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

UPSTREAM = Path("upstream/mattpocock")
HOST_SKILLS = (Path(".claude/skills"), Path(".agents/skills"))
RECEIPT = ".devkit-upstream.json"
NAMES = (
    "codebase-design",
    "improve-codebase-architecture",
    "domain-modeling",
    "grill-with-docs",
    "grilling",
    "tdd",
    "code-review",
)


def is_upstream(entry: dict) -> bool:
    return entry.get("source") == "upstream"


def source_dir(toolkit: Path, name: str, entry: dict) -> Path:
    return toolkit / (UPSTREAM if is_upstream(entry) else Path("skills")) / name


def skill_directory(path: Path) -> Path | None:
    if len(path.parts) >= 3 and path.parts[2] in NAMES and Path(*path.parts[:2]) in HOST_SKILLS:
        return Path(*path.parts[:3])
    return None


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def bundle(toolkit: Path, name: str, entry: dict) -> dict[Path, bytes]:
    if name not in NAMES:
        raise ValueError(f"未收录的上游技能 {name}")
    directory = source_dir(toolkit, name, entry)
    files = {p.relative_to(directory): p.read_bytes() for p in sorted(directory.rglob("*")) if p.is_file()}
    skill = Path("SKILL.md")
    meta = Path("agents/openai.yaml")
    if not {skill, meta} <= files.keys():
        raise ValueError(f"上游技能 {name} 缺少 SKILL.md 或 agents/openai.yaml")
    raw = files[skill].decode()
    header = re.match(r"^---\n(.*?)\n---\n", raw, re.S)
    if header is None or f"name: {name}" not in header[1].splitlines():
        raise ValueError(f"上游技能 {name} 缺少有效的 name")
    files[Path("LICENSE")] = (toolkit / UPSTREAM / "LICENSE").read_bytes()
    ledger = (toolkit / UPSTREAM / "SOURCE.md").read_text(encoding="utf-8")
    listed = {}
    for path, digest in re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|$", ledger, re.M):
        parts = Path(path).parts
        if path == "LICENSE":
            listed[Path(path)] = digest
        elif len(parts) > 3 and parts[0] == "skills" and parts[2] == name:
            listed[Path(*parts[3:])] = digest
    if {p: _sha(data) for p, data in files.items()} != listed:
        raise ValueError(f"上游技能 {name} 的原件、许可证或配套资料与 SOURCE.md 不符")

    if entry.get("invoke") == "manual":
        # Refuse ambiguous or contrary upstream policy, never rewrite the original.
        claude = [line for line in header[1].splitlines() if "disable-model-invocation:" in line]
        codex = [line for line in files[meta].decode().splitlines() if "allow_implicit_invocation:" in line]
        if (
            (claude and claude != ["disable-model-invocation: true"])
            or (
                codex
                and (
                    codex != ["  allow_implicit_invocation: false"]
                    or "\npolicy:\n  allow_implicit_invocation: false\n" not in "\n" + files[meta].decode() + "\n"
                )
            )
            or (not codex and re.search(rb"^policy\s*:", files[meta], re.M))
        ):
            raise ValueError(f"上游 {name} 触发策略与 manual 冲突；保留原件，不启用")
    out = {}
    for host in HOST_SKILLS:
        contents = files.copy()
        if entry.get("invoke") == "manual":
            if host == HOST_SKILLS[0] and "disable-model-invocation:" not in header[1]:
                contents[skill] = raw.replace("\n---\n", "\ndisable-model-invocation: true\n---\n", 1).encode()
            if host == HOST_SKILLS[1] and b"allow_implicit_invocation:" not in files[meta]:
                contents[meta] = files[meta].rstrip(b"\n") + b"\npolicy:\n  allow_implicit_invocation: false\n"
        hashes = {p.as_posix(): _sha(data) for p, data in contents.items()}
        contents[Path(RECEIPT)] = (json.dumps(hashes, indent=2, sort_keys=True) + "\n").encode()
        out.update({host / name / path: data for path, data in contents.items()})
    return out


def expected_dirs(paths) -> set[Path]:
    return {p.parent for p in paths if p.name == RECEIPT and skill_directory(p) == p.parent}


def inspect(root: Path, directory: Path) -> tuple[set[Path], bool]:
    """Return Kit-owned files and whether the directory can be installed here."""
    for rel in (*reversed(directory.parents), directory):
        path = root / rel
        if path.is_symlink() or (path.exists() and not path.is_dir()):
            return set(), False
    folder = root / directory
    marker = folder / RECEIPT
    if marker.is_symlink():
        return set(), False
    try:
        if not marker.exists():
            return set(), not folder.exists() or not any(folder.iterdir())
        if not marker.is_file():
            return set(), False
        recorded = json.loads(marker.read_bytes())
        files = {}
        for path in folder.rglob("*"):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                return set(), False
            if path.is_file() and path != marker:
                files[path.relative_to(folder).as_posix()] = _sha(path.read_bytes())
    except (ValueError, OSError):
        return set(), False
    if not files or files != recorded:
        return set(), False
    return {directory / name for name in (*files, RECEIPT)}, True


def collision(directory: Path) -> str:
    return f"上游技能目录 {directory.as_posix()} 与项目现有文件冲突，请核对并保留项目副本"


def conflicts(root: Path, directories: set[Path]) -> list[str]:
    return [collision(p) for p in sorted(directories) if not inspect(root, p)[1]]
