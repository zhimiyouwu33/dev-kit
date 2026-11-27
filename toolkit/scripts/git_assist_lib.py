"""git 助手的公共函数：运行 git、worktree 映射、分支命名、检查脚本（ADR 0018）。只用标准库。"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

MAX_LINES = 5


def git(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=False)


def emit(lines: list[str], err: bool = False) -> None:
    """每个动作的输出不超过 5 行；超出的折叠成最后一行。"""
    if len(lines) > MAX_LINES:
        lines = [*lines[: MAX_LINES - 1], f"……另有 {len(lines) - MAX_LINES + 1} 行"]
    for line in lines:
        print(line, file=sys.stderr if err else sys.stdout)


def fail(*lines: str) -> int:
    emit(list(lines), err=True)
    return 1


def clip(items: list[str], limit: int = 4) -> str:
    shown = "、".join(items[:limit])
    return shown + (f" 等 {len(items)} 项" if len(items) > limit else "")


def feat_branch(node: str) -> str:
    return "feat/" + node.replace("/", "-")  # 与 spawn.py 一致


def integ_branch(node: str) -> str:
    return "integ/" + node.split("/")[0]


def ref_exists(ref: str, cwd: Path) -> bool:
    return git("rev-parse", "--verify", "--quiet", ref, cwd=cwd).returncode == 0


def head(cwd: Path) -> str:
    return git("rev-parse", "HEAD", cwd=cwd).stdout.strip()


def is_clean(cwd: Path) -> bool:
    return git("status", "--porcelain", cwd=cwd).stdout.strip() == ""


def is_ancestor(a: str, b: str, cwd: Path) -> bool:
    return git("merge-base", "--is-ancestor", a, b, cwd=cwd).returncode == 0


def worktrees(cwd: Path) -> dict[str, Path]:
    """已检出分支 -> worktree 路径；第一项是主工作区。游离 HEAD 的 worktree 不收录。"""
    out: dict[str, Path] = {}
    path: Path | None = None
    for line in git("worktree", "list", "--porcelain", cwd=cwd).stdout.splitlines():
        if line.startswith("worktree "):
            path = Path(line[9:])
        elif line.startswith("branch refs/heads/") and path is not None:
            out[line[18:]] = path
    return out


def main_worktree(cwd: Path) -> Path:
    first = git("worktree", "list", "--porcelain", cwd=cwd).stdout.splitlines()[0]
    return Path(first[9:])


def changed_paths(cwd: Path) -> list[str]:
    """git status 里全部改动的路径（含未跟踪文件逐个展开；重命名的新旧路径都列出）。"""
    raw = subprocess.run(
        ["git", "--no-optional-locks", "status", "--porcelain", "-z", "-uall"], cwd=cwd, capture_output=True, check=True
    )
    parts = os.fsdecode(raw.stdout).split("\0")
    paths: list[str] = []
    i = 0
    while i < len(parts) and parts[i]:
        entry = parts[i]
        paths.append(entry[3:])
        if entry[0] in "RC" or entry[1] in "RC":
            i += 1
            if i < len(parts) and parts[i]:
                paths.append(parts[i])
        i += 1
    return paths


def run_script(wt: Path, script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(wt / "toolkit" / "scripts" / script), "--root", str(wt), *args],
        cwd=wt,
        text=True,
        capture_output=True,
        check=False,
    )


def tail(proc: subprocess.CompletedProcess, n: int = 3) -> list[str]:
    text = [x for x in (proc.stdout + proc.stderr).splitlines() if x.strip()]
    return text[-n:] if text else ["（无输出）"]


def check_docs(wt: Path) -> list[str] | None:
    """跑文档检查；通过返回 None，否则返回最后几行输出。"""
    r = run_script(wt, "docs_lint.py")
    return None if r.returncode == 0 else ["文档检查未通过：", *tail(r)]


def check_all(wt: Path, test_args: list[str] | None = None) -> list[str] | None:
    """合并后的检查：测试摘要（test_args 限定范围）、文档检查与契约检查。

    范围按合并层级选：节点并入集成分支只跑本节点测试，集成分支并入 main 跑除验收测试外的全部测试。
    派发前写好的验收测试（modules/integration）在所有节点合入前必然失败，由验收与发布两步把关。
    """
    scope_args = []
    for arg in test_args or []:
        if not arg.startswith("-"):
            scope_args.extend(["--require-passed-in", arg])
    r = run_script(wt, "run_tests.py", *scope_args, *(["--", *test_args] if test_args else []))
    if r.returncode != 0:  # runner 已将合法空项目和排除范围转换为 0
        return ["测试未通过：", *tail(r)]
    problem = check_docs(wt)
    if problem:
        return problem
    if (wt / "toolkit" / "scripts" / "contracts_check.py").is_file():
        c = run_script(wt, "contracts_check.py")
        if c.returncode != 0:
            return ["契约检查未通过：", *tail(c)]
    return None
