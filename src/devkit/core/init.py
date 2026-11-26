"""devkit init：从包内模板创建新项目。"""

from __future__ import annotations

import subprocess
from datetime import date
from pathlib import Path

from devkit import __version__
from devkit.core import manifest, vendor
from devkit.core.templates import _copy_tree, available_langs, materialize, slug_from, valid_slug  # noqa: F401
from devkit.runtime import gen_adapters

NEXT_STEPS = (
    "接下来四步：",
    "  1. 先和 Agent 讨论这个项目",
    "  2. 写 docs/architecture/00-overview.md",
    "  3. 需要时再运行 Agent 自带的初始化，把结论写进 AGENTS.md（CLAUDE.md 只保留 @AGENTS.md 一行，检查会拦截）",
    "  4. 最后用 devkit-split 拆分模块",
)


INSTALL_CMD = {"python": "uv sync", "node": "npm install"}


class InitError(Exception):
    """init 的前置条件不满足。"""


def _in_git_repo(path: Path) -> bool:
    r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=path, capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "true"


def _git(path: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=path, check=True, capture_output=True, text=True)


def _resolve_slug(target: Path, lang: str | None, slug: str | None) -> str | None:
    if lang is None:
        return None
    langs = available_langs()
    if lang not in langs:
        raise InitError(f"未知语言 {lang}；可用语言：{'、'.join(langs) or '无'}")
    if slug is not None:
        if not valid_slug(slug):
            raise InitError(f"--slug {slug} 不合法：小写字母开头，只含小写字母、数字、短横线")
        return slug
    derived = slug_from(target.resolve().name)
    if derived is None:
        raise InitError(f"无法从目录名 {target.resolve().name} 推出项目标识，请用 --slug 指定")
    return derived


def init_project(target: Path, name: str, lang: str | None = None, slug: str | None = None) -> list[str]:
    """创建项目，返回要打印的信息行。目录已存在且非空时抛 InitError。"""
    slug = _resolve_slug(target, lang, slug)
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise InitError(f"{target} 已存在且非空；已有项目请等 Phase 2 的 devkit adopt")
    target.mkdir(parents=True, exist_ok=True)
    root = target.resolve()
    today = date.today().isoformat()
    materialize(root, name, today, lang, slug)
    for hook in sorted((root / "githooks").glob("*")):  # 所有 git 钩子都要可执行，否则 git 会跳过
        if hook.is_file():
            hook.chmod(0o755)
    vendor.vendor(root)
    if gen_adapters.main(["--root", str(root)]) != 0:
        raise InitError("生成适配文件失败")
    lines = [f"已创建项目 {name}：{root}"]
    if not _in_git_repo(root):
        _git(root, "init", "-b", "main")
        _git(root, "config", "core.hooksPath", "githooks")
        lines.append("已初始化 git 仓库（分支 main，core.hooksPath=githooks，未提交）")
    for rel in manifest.list_files(root):
        if manifest.classify(rel) == "merge":
            manifest.save_base(root, rel)
    options = {"name": name} if lang is None else {"name": name, "lang": lang, "slug": slug}
    manifest.write_manifest(root, __version__, options)
    total = sum(1 for f in root.rglob("*") if f.is_file() and ".git" not in f.relative_to(root).parts)
    lines.append(f"共 {total} 个文件，清单：.devkit/manifest.json")
    if lang in INSTALL_CMD:
        lines.append(f"先运行 {INSTALL_CMD[lang]} 生成锁文件，并随第一次提交入库（提交前检查会拦截缺锁文件）")
    return [*lines, *NEXT_STEPS]
