"""git 助手测试共用的夹具与辅助函数（从 test_git_assist.py 拆出，保持每个文件不超过 250 行）。"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git, run_script
from dispatch_fixture import approve_dispatch
from test_spawn import prepare

from devkit.runtime import git_assist

NODE = "domains/billing"
FEAT, INTEG = "feat/domains-billing", "integ/domains"


@pytest.fixture
def ctx(repo: Path):
    """已派发 domains/billing 的仓库；返回 (主仓库, 节点 worktree)。"""
    prepare(repo)
    approve_dispatch(repo)
    dispatched = run_script(repo, "spawn.py", NODE)
    assert dispatched.returncode == 0, dispatched.stderr
    return repo, repo.parent / "proj-wt" / "domains-billing"


def ga(repo: Path, *args: str, capsys=None):
    rc = git_assist.main(["--root", str(repo), *args])
    out = capsys.readouterr() if capsys else None
    return rc, out


def write(wt: Path, rel: str, text: str) -> None:
    p = wt / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def write_tested_module(wt: Path, module: str, key: str, value: int) -> None:
    """给成功合并场景提供实际被测的节点代码。"""
    write(wt, f"modules/{NODE}/src/{module}.py", f"{key} = {value}\n")
    write(
        wt,
        f"modules/{NODE}/tests/test_{module}.py",
        "from pathlib import Path\nfrom runpy import run_path\n\n"
        f"def test_{module}():\n"
        f"    source = Path(__file__).resolve().parents[1] / 'src' / '{module}.py'\n"
        f"    assert run_path(str(source))['{key}'] == {value}\n",
    )


def commit_all(wt: Path, msg: str) -> None:
    git(wt, "add", "-A")
    git(wt, "commit", "-q", "-m", msg)


def rev(repo: Path, ref: str) -> str:
    return git(repo, "rev-parse", ref).stdout.strip()


def lines(cap) -> int:
    return len((cap.out + cap.err).strip().splitlines())
