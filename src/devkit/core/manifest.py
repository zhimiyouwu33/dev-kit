"""项目清单 .devkit/manifest.json 与文件三分类（ADR 0009）。

分类规则暂定，Phase 2 再用 ADR 定案：
- managed：升级时可直接覆盖
- merge：升级时三方合并
- scaffold：生成后归用户，升级不碰
"""

from __future__ import annotations

import hashlib
import json
from datetime import date
from fnmatch import fnmatchcase
from pathlib import Path

MANAGED = (
    "toolkit/scripts/*",
    "toolkit/generated/*",
    ".claude/skills/devkit-*",
    ".claude/agents/devkit-*",
    ".agents/skills/devkit-*",
    "githooks/*",
    ".claude/settings.json",
)
MERGE = (
    "docs/NAMING.md",
    "docs/STYLE.md",
    ".gitignore",
    "toolkit/agents.toml",
    "toolkit/skills/*",
    "toolkit/agents/*",
)
SKIP_DIRS = (".git",)
MANIFEST = ".devkit/manifest.json"


def _match(rel: str, patterns: tuple[str, ...]) -> bool:
    # fnmatch 的 * 可跨目录，正好对应 ** 语义
    return any(fnmatchcase(rel, p) for p in patterns)


def classify(rel_path: str) -> str:
    """返回 "managed" | "scaffold" | "merge"。"""
    rel = rel_path.replace("\\", "/")
    if _match(rel, MANAGED):
        return "managed"
    if _match(rel, MERGE):
        return "merge"
    return "scaffold"


def _files(root: Path) -> list[str]:
    out = []
    for f in root.rglob("*"):
        rel = f.relative_to(root)
        if rel.parts[0] in SKIP_DIRS or not f.is_file():
            continue
        if rel.as_posix() != MANIFEST:
            out.append(rel.as_posix())
    return sorted(out)


def write_manifest(root: Path, version: str, options: dict) -> Path:
    """扫描 root 下全部文件（不含 .git 与清单自身），写 .devkit/manifest.json。"""
    files = {
        rel: {"class": classify(rel), "sha256": hashlib.sha256((root / rel).read_bytes()).hexdigest()}
        for rel in _files(root)
    }
    data = {
        "devkit_version": version,
        "created": date.today().isoformat(),
        "options": options,
        "files": files,
    }
    path = root / MANIFEST
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
