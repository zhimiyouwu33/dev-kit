"""项目清单 .devkit/manifest.json 与文件三分类（ADR 0009、ADR 0017）。

分类规则见 ADR 0017，先匹配 managed，再匹配 merge，其余为 scaffold：
- managed：devkit 拥有，升级时可直接覆盖
- merge：用户可能扩展，升级时三方合并（基线在 .devkit/base/）
- scaffold：生成后归用户，升级不碰
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from fnmatch import fnmatchcase
from pathlib import Path

from devkit.runtime import upstream_skills

MANAGED = (
    "toolkit/scripts/*",
    "toolkit/upstream/mattpocock/*",
    "toolkit/generated/*",
    ".claude/skills/devkit-*",
    ".claude/agents/devkit-*",
    ".agents/skills/devkit-*",
    "githooks/*",
    ".claude/settings.json",
    "docs/agents/skills.md",
    "docs/agents/devkit-commands.md",
)
MERGE = (
    "docs/engineering.md",
    "docs/NAMING.md",
    "docs/STYLE.md",
    ".gitignore",
    "toolkit/agents.toml",
    "toolkit/skills/*",
    "toolkit/agents/*",
    ".github/workflows/ci.yml",
    "biome.json",
    "tsconfig.json",
)
SKIP_DIRS = (".git",)
MANIFEST = ".devkit/manifest.json"
BASE_DIR = ".devkit/base"


class UnsafeProjectPath(ValueError):
    """目标路径不能安全地解释为项目内的普通路径。"""


def project_path(root: Path, rel: str) -> Path:
    path = Path(rel)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise UnsafeProjectPath(f"路径必须位于项目内：{rel}")
    target = root
    for part in path.parts:
        target /= part
        if target.is_symlink():
            raise UnsafeProjectPath(f"路径经过符号链接，请先核对：{rel}")
    return target


def _match(rel: str, patterns: tuple[str, ...]) -> bool:
    # fnmatch 的 * 可跨目录，正好对应 ** 语义
    return any(fnmatchcase(rel, p) for p in patterns)


def owned_role(rel: str, record: dict) -> bool:
    path = Path(rel)
    return (
        path.parent == Path(".codex/agents") and path.match("devkit-*.toml") and record.get("class") == "project-role"
    )


def classify(rel_path: str) -> str:
    """返回 "managed" | "scaffold" | "merge"。"""
    rel = rel_path.replace("\\", "/")
    if _match(rel, MANAGED) or upstream_skills.skill_directory(Path(rel)) is not None:
        return "managed"
    if _match(rel, MERGE):
        return "merge"
    return "scaffold"


def list_files(root: Path) -> list[str]:
    out = []
    for f in root.rglob("*"):
        rel = f.relative_to(root)
        if rel.parts[0] in SKIP_DIRS or rel.parts[0] == ".devkit" or not f.is_file():
            continue
        out.append(rel.as_posix())
    return sorted(out)


def tree_bytes(root: Path) -> dict[str, bytes]:
    return {rel: (root / rel).read_bytes() for rel in list_files(root)}


def write_manifest(root: Path, version: str, options: dict) -> Path:
    """扫描 root 下全部文件（不含 .git 与 .devkit/），写 .devkit/manifest.json。"""
    files = {
        rel: {"class": classify(rel), "sha256": hashlib.sha256((root / rel).read_bytes()).hexdigest()}
        for rel in list_files(root)
    }
    data = {
        "devkit_version": version,
        "template_version": version,
        "created": date.today().isoformat(),
        "options": options,
        "files": files,
    }
    path = root / MANIFEST
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def save_base(root: Path, rel: str) -> Path:
    """把 root 下 rel 文件当前内容存为三方合并基线 .devkit/base/<rel>。"""
    dest = root / BASE_DIR / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes((root / rel).read_bytes())
    return dest


def read_base(root: Path, rel: str) -> bytes | None:
    """读取基线内容，不存在返回 None。"""
    path = root / BASE_DIR / rel
    return path.read_bytes() if path.is_file() else None
