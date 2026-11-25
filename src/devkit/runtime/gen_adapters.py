#!/usr/bin/env python3
"""由 toolkit/agents.toml 和 toolkit/skills、toolkit/agents 生成 Claude Code 与 Codex 的适配文件。

生成物（名字统一加 devkit- 前缀）：
  .claude/skills/devkit-<名字>/     Claude Code 技能，frontmatter 带 model、effort 等 Claude 扩展字段
  .claude/agents/devkit-<名字>.md   Claude Code 子 Agent
  .agents/skills/devkit-<名字>/     Codex 技能，只保留跨工具通用的 name 与 description
  toolkit/generated/codex-profiles/ Codex 的 profile 文件
  toolkit/generated/codex-agents/   Codex 子 Agent（devkit gen --install-user 复制到 ~/.codex/agents/）
  toolkit/generated/codex-hooks.json Codex 用户级 hooks 定义

旧产物迁移：不在输出集合里、且含生成标记行的文件会被删除；不含标记的文件不碰。

用法：
  python3 toolkit/scripts/gen_adapters.py [--root 目录]          生成
  python3 toolkit/scripts/gen_adapters.py [--root 目录] --check  只检查生成物是否是最新的
"""

from __future__ import annotations

import argparse
import shutil
import sys
from collections.abc import Sequence
from pathlib import Path

try:
    from . import gen_adapters_build as b
except ImportError:
    import gen_adapters_build as b

SCAN_DIRS = (".claude/skills", ".claude/agents", ".agents/skills", "toolkit/generated")
MARKERS = (b.LEGACY_MARKER.encode(), b"devkit-agent-form=")


def managed_dirs(cfg: dict) -> list[Path]:
    names = [b.PREFIX + n for n in cfg.get("skills", {})]
    return [Path(base) / n for base in (".claude/skills", ".agents/skills") for n in names]


def is_generated(root: Path, rel: Path, data: bytes) -> bool:
    """判断一个已存在的文件是否由生成器产生：含生成标记；或位于 devkit- 前缀的技能目录（该命名空间归生成器所有）；
    或是旧版生成器原样复制的技能资料（与 toolkit/skills/ 下的源文件逐字节相同）。"""
    if any(m in data for m in MARKERS):
        return True
    parts = rel.parts
    if len(parts) >= 4 and parts[1] == "skills":
        if parts[2].startswith(b.PREFIX):
            return True
        src = root / "toolkit" / "skills" / parts[2] / Path(*parts[3:])
        return src.is_file() and src.read_bytes() == data
    return False


def legacy_files(root: Path, out: dict[Path, bytes]) -> list[Path]:
    """不在输出集合里、但可证明由生成器产生的文件（相对路径）；其他文件一律不碰。"""
    found = []
    for base in SCAN_DIRS:
        d = root / base
        if not d.is_dir():
            continue
        for f in sorted(d.rglob("*")):
            rel = f.relative_to(root)
            if f.is_file() and not f.is_symlink() and rel not in out and is_generated(root, rel, f.read_bytes()):
                found.append(rel)
    return found


def prune_empty(root: Path, rel: Path) -> None:
    """删除 rel 所在的空目录链，止于扫描根目录（不删扫描根本身）。"""
    stops = {root / s for s in SCAN_DIRS}
    d = (root / rel).parent
    while d not in stops and d != root and d.is_dir() and not any(d.iterdir()):
        d.rmdir()
        d = d.parent


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2], help="项目根目录")
    a = ap.parse_args(argv)
    root = a.root.resolve()
    cfg = b.load_config(root / "toolkit")
    out, errors = b.build(cfg, root / "toolkit")
    if errors:
        for e in errors:
            print(f"E {e}", file=sys.stderr)
        return 1
    legacy = legacy_files(root, out)

    if a.check:
        stale = [
            rel.as_posix()
            for rel, data in out.items()
            if not (root / rel).exists() or (root / rel).read_bytes() != data
        ]
        extra = set(legacy)
        for d in managed_dirs(cfg):
            if (root / d).is_dir():
                extra |= {
                    f.relative_to(root) for f in (root / d).rglob("*") if f.is_file() and f.relative_to(root) not in out
                }
        stale += [r.as_posix() + "（多余）" for r in sorted(extra)]
        if stale:
            print("生成物不是最新的，请运行 python3 toolkit/scripts/gen_adapters.py：", file=sys.stderr)
            for s in stale:
                print(f"  {s}", file=sys.stderr)
            return 1
        print(f"生成物是最新的（{len(out)} 个文件）")
        return 0

    for d in managed_dirs(cfg):
        shutil.rmtree(root / d, ignore_errors=True)
    for rel in legacy:
        (root / rel).unlink()
        prune_empty(root, rel)
    for rel, data in out.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    print(f"已生成 {len(out)} 个文件" + (f"，删除旧产物 {len(legacy)} 个" if legacy else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
