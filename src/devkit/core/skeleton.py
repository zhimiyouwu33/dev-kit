"""devkit skeleton check：骨架测试通过时，在当前提交上打 tag skeleton/<短提交号>。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

TAG_PREFIX = "skeleton/"
CHECKS = (
    ("测试", "run_tests.py", ()),
    ("文档检查", "docs_lint.py", ()),
    ("tree 检查", "tree_to_mermaid.py", ("--check",)),
)


def git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, text=True, capture_output=True)


def run_checks(root: Path) -> list[str]:
    """依次运行三项检查（不因前一项失败而中止），返回失败项名称。"""
    failed = []
    for name, script, extra in CHECKS:
        path = root / "toolkit" / "scripts" / script
        if not path.is_file():
            print(f"E 缺少 toolkit/scripts/{script}", file=sys.stderr)
            failed.append(name)
            continue
        print(f"== {name} ==", flush=True)
        r = subprocess.run([sys.executable, str(path), "--root", str(root), *extra], cwd=root, text=True)
        if r.returncode != 0:
            failed.append(name)
    return failed


def check(root: Path) -> int:
    """要求工作区干净；三项检查全部通过才打附注 tag。返回退出码。"""
    head = git(root, "rev-parse", "--short", "HEAD")
    if head.returncode != 0:
        print("E 仓库还没有任何提交，无法记录骨架", file=sys.stderr)
        return 1
    if git(root, "status", "--porcelain").stdout.strip():
        print("E 工作区有未提交的改动，请先提交，骨架 tag 必须对应一个确定的提交", file=sys.stderr)
        return 1
    tag = TAG_PREFIX + head.stdout.strip()
    if git(root, "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}").returncode == 0:
        print(f"tag {tag} 已存在，跳过（该提交已有测试、文档和拆分树检查记录）")
        return 0
    failed = run_checks(root)
    if failed:
        print(f"E 骨架未通过，未打 tag。失败项：{'、'.join(failed)}", file=sys.stderr)
        return 1
    r = git(root, "tag", "-a", tag, "-m", "骨架检查通过：测试、文档检查、tree 检查")
    if r.returncode != 0:
        print(f"E 打 tag 失败：{r.stderr.strip()}", file=sys.stderr)
        return 1
    print(f"骨架通过，已打 tag {tag}（测试、文档和拆分树；关键连接见设计旅程与 design verify）")
    return 0
