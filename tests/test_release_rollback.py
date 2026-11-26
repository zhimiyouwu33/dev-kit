"""发布与回退：在 tmp_path 里搭一个两节点小项目，复现试点的回退场景（ADR 0010）。"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from conftest import git
from test_lang_node import MAJOR

from devkit.core import lockfile
from devkit.core.release import discover_nodes
from devkit.runtime import git_assist_lib as lib

SRC = Path(__file__).resolve().parents[1] / "src" / "devkit"

CONTRACT = """# 契约：todo-service

- 版本：{v}
- 提供方：domains/todo
- 消费方：shells/cli

## 变更记录
| 版本 | 日期 | 变更 | 是否破坏兼容 |
|---|---|---|---|
{rows}
"""
INDEX = (
    "# 索引\n\n| 路径 | 说明 | 负责 | 状态 | 更新 |\n|---|---|---|---|---|\n"
    "| docs/architecture/tree.md | 拆分树 | 总包 | 有效 | 2026-11-25 |\n"
    "| contracts/todo-service.md | 契约 | 总包 | 有效 | 2026-11-25 |\n"
)
ROW = "| {v} | 2026-11-25 | 变更 | 否 |"
TREE = """# 拆分树

- 版本：v0.1
- 状态：已确认

## 节点
| 节点 | 类型 | 职责（一句话） | 依赖契约 | 分支 | 负责 Agent |
|---|---|---|---|---|---|
| domains/todo | 领域 | 待办 | | integ/domains | |
| shells/cli | 外壳 | 命令行 | domains/todo | integ/shells | |
| integration | 集成 | 验收 | 全部 | main | 总包 |
"""


def write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


TEMPLATE = SRC / "templates" / "project" / "modules" / "_node-template"


def copy_node_skeleton(root: Path, node: str) -> None:
    """复制节点模板里的必需文件（INDEX、memory 等），让 docs_lint 的节点结构检查通过。"""
    for f in TEMPLATE.rglob("*"):
        rel = f.relative_to(TEMPLATE)
        if f.is_file() and rel.parts[0] not in ("spec", "tests") and rel.name != "CHANGELOG.md":
            write(root, f"modules/{node}/{rel.as_posix()}", f.read_text(encoding="utf-8"))


def set_version(root: Path, ver: str, *, prev: tuple[str, ...] = ()) -> None:
    """把项目写成某个版本的样子：契约、SPEC 依赖、两份 CHANGELOG、节点代码与集成测试。"""
    minor = ".".join(ver.split(".")[:2])
    rows = "\n".join(ROW.format(v=v) for v in (*prev, ver))
    write(root, "contracts/todo-service.md", CONTRACT.format(v=ver, rows=rows))
    write(root, "modules/shells/cli/spec/SPEC.md", f"# cli SPEC\n\n## 依赖\n- 契约 todo-service ^{minor}\n")
    write(root, "modules/domains/todo/spec/SPEC.md", "# todo SPEC\n\n## 职责\n待办\n")
    for node in ("domains/todo", "shells/cli"):
        write(root, f"modules/{node}/CHANGELOG.md", f"# 变更记录\n\n## [未发布]\n\n## [{ver}] - 2026-11-25\n")
        name = node.split("/")[1]
        write(root, f"modules/{node}/tests/check{name}.py", f"def test_{name}():\n    assert '{ver}' == '{ver}'\n")
        write(root, f"modules/{node}/tests/code{ver.replace('.', '')}.py", ver)
    write(root, "modules/integration/tests/checke2e.py", f"def test_e2e():\n    assert '{ver}'\n")
    for old in prev or ():
        for node in ("domains/todo", "shells/cli"):
            (root / f"modules/{node}/tests/code{old.replace('.', '')}.py").unlink(missing_ok=True)


def commit(root: Path, msg: str) -> None:
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", msg)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    root = tmp_path / "proj"
    root.mkdir()
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.name", "test")
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "commit.gpgsign", "false")
    write(root, "docs/INDEX.md", INDEX)
    write(root, "docs/architecture/tree.md", TREE)
    write(root, "pytest.ini", "[pytest]\npython_files = check*.py\n")
    write(root, ".gitignore", "__pycache__/\n.pytest_cache/\n")
    for node in ("domains/todo", "shells/cli"):
        copy_node_skeleton(root, node)
    set_version(root, "0.1.0")
    commit(root, "chore: init")
    return root


def run(root: Path, name: str, *argv: str) -> int:
    from devkit.cli import main

    return main([name, *argv, "--root", str(root)])


def tags(root: Path) -> set[str]:
    return set(git(root, "tag", "--list").stdout.split())


def release_010(root: Path) -> None:
    assert run(root, "release", "0.1.0", "--yes") == 0


def release_020(root: Path) -> None:
    release_010(root)
    set_version(root, "0.2.0", prev=("0.1.0",))
    commit(root, "feat: bump to 0.2")
    assert run(root, "release", "0.2.0", "--yes") == 0


def test_lockfile_roundtrip():
    text = (
        "release: 0.2.1\ndate: 2026-11-25\ncontracts:\n  a: 0.1.0\nmodules:\n  x/y: 0.1.0\n"
        "verified_by: e2e @ abc\nrollback_of: 0.1.0\n"
    )
    lock = lockfile.parse(text)
    assert lock.modules == {"x/y": "0.1.0"} and lock.rollback_of == "0.1.0"
    assert lockfile.render(lock) == text
    assert lockfile.parse(lockfile.render(lockfile.Lock("1.0.0", "d"))).rollback_of is None


def test_release_plan_without_yes_writes_nothing(project: Path, capsys):
    assert run(project, "release", "0.1.0") == 1
    out = capsys.readouterr().out
    assert "release/v0.1.0" in out and "domains/todo/v0.1.0" in out and "todo-service: 0.1.0" in out
    assert not (project / "release.lock").exists() and tags(project) == set()
    assert lib.is_clean(project)


def test_release_with_yes(project: Path):
    tested = lib.head(project)
    release_010(project)
    lock = lockfile.read(project / "release.lock")
    assert lock.verified_by == f"modules/integration/tests @ {tested} (passed=1, skipped=0)"
    assert lock.release == "0.1.0" and lock.contracts == {"todo-service": "0.1.0"}
    assert lock.modules == {"domains/todo": "0.1.0", "shells/cli": "0.1.0"}
    assert tags(project) == {"release/v0.1.0", "domains/todo/v0.1.0", "shells/cli/v0.1.0"}
    assert git(project, "log", "-1", "--format=%s").stdout.strip() == "chore(release): 0.1.0"
    assert git(project, "rev-parse", "release/v0.1.0^{commit}").stdout == git(project, "rev-parse", "HEAD").stdout


def test_release_refused_when_tests_fail(project: Path, capsys):
    write(project, "modules/domains/todo/tests/checktodo.py", "def test_x():\n    assert False\n")
    commit(project, "test: break")
    assert run(project, "release", "0.1.0", "--yes") == 1
    assert "测试未通过" in capsys.readouterr().err
    assert tags(project) == set() and not (project / "release.lock").exists()


@pytest.mark.parametrize("case", ["missing", "empty", "skip", "fail"])
def test_release_requires_executed_integration_cases(project: Path, case: str, capsys):
    suite = project / "modules/integration/tests/checke2e.py"
    suite.unlink()
    if case == "empty":
        suite.write_text("# no cases\n")
    elif case == "skip":
        suite.write_text("import pytest\n@pytest.mark.skip\ndef test_e2e(): pass\n")
    elif case == "fail":
        suite.write_text("def test_e2e(): assert False\n")
    else:
        suite.parent.rmdir()
    commit(project, "test: change shared suite")
    assert run(project, "release", "0.1.0", "--yes") == 1
    captured = capsys.readouterr()
    assert "verified_by:" not in captured.out and "modules/integration/tests" in captured.err
    assert not tags(project) and not (project / "release.lock").exists()


def test_pytest_addopts_outside_shared_suite_cannot_satisfy_release(project: Path, capsys):
    write(project, "pytest.ini", "[pytest]\npython_files = check*.py\naddopts = modules/domains/todo/tests\n")
    write(project, "modules/integration/tests/checke2e.py", "# empty\n")
    commit(project, "test: collect extra passing unit by default")
    assert run(project, "release", "0.1.0", "--yes") == 1
    assert "共同验收测试未通过" in capsys.readouterr().err
    assert not (project / "release.lock").exists() and not tags(project)


@pytest.mark.skipif(MAJOR is None or MAJOR < 24, reason="需要 Node 24 及以上")
def test_shared_node_cases_drive_default_tests_and_release(project: Path, capsys):
    write(project, "package.json", '{"workspaces": ["modules/domains/todo"]}')
    write(project, "modules/domains/todo/tests/unit.test.mjs", "import {test} from 'node:test'; test('ok',()=>{});")
    shared = "modules/integration/tests/shared.test.mjs"
    write(project, shared, "import {test} from 'node:test'; test('bad',()=>{throw Error('bad')});")
    commit(project, "test: fail shared case outside workspaces")
    from devkit.runtime import run_tests

    assert run_tests.main(["--root", str(project)]) == 1
    assert run(project, "release", "0.1.0") == 1
    assert "verified_by:" not in capsys.readouterr().out
    for text in ["", "test.skip('later',()=>{})", "describe('empty',()=>{})"]:
        write(project, shared, f"import {{test,describe}} from 'node:test'; {text}")
        commit(project, "test: absent shared coverage")
        assert run(project, "release", "0.1.0", "--yes") == 1
        assert not tags(project) and "verified_by:" not in capsys.readouterr().out
    write(project, shared, "import {test} from 'node:test'; test('ok',()=>{}); test.skip('future',()=>{});")
    commit(project, "test: exercise shared behavior")
    assert run(project, "release", "0.1.0") == 1
    assert f"modules/integration/tests @ {lib.head(project)} (passed=1, skipped=1)" in capsys.readouterr().out


def test_release_refused_off_main_or_dirty(project: Path, capsys):
    write(project, "stray.txt", "x")
    assert run(project, "release", "0.1.0", "--yes") == 1
    assert "工作区不干净" in capsys.readouterr().err


def test_release_refused_when_node_tag_points_elsewhere(project: Path, capsys):
    release_010(project)
    write(project, "modules/domains/todo/new.txt", "changed")
    commit(project, "feat: change todo")
    assert run(project, "release", "0.1.1") == 1
    assert "请先升节点版本" in capsys.readouterr().err


def test_discover_nodes_skips_integration_and_templates(project: Path):
    write(project, "modules/integration/CHANGELOG.md", "## [0.1.0] - x\n")
    write(project, "modules/_node-template/CHANGELOG.md", "## [0.1.0] - x\n")
    assert discover_nodes(project) == {"domains/todo": "0.1.0", "shells/cli": "0.1.0"}


def test_rollback_alone_refused_with_closure(project: Path, capsys):
    release_020(project)
    assert run(project, "rollback", "domains/todo", "--to", "0.1.0", "--yes") == 1
    err = capsys.readouterr().err
    assert "shells/cli" in err and "--with shells/cli" in err
    assert git(project, "branch", "--list", "rollback/*").stdout.strip() == ""
    assert lib.is_clean(project)


def test_rollback_with_closure_restores_release(project: Path, capsys):
    release_020(project)
    assert run(project, "rollback", "domains/todo", "--to", "0.1.0", "--with", "shells/cli") == 1
    assert "rollback/domains-todo-0.1.0" in capsys.readouterr().out
    assert tags(project).isdisjoint({"release/v0.2.1"})
    assert run(project, "rollback", "domains/todo", "--to", "0.1.0", "--with", "shells/cli", "--yes") == 0
    assert git(project, "diff", "release/v0.1.0", "HEAD", "--", "modules", "contracts").stdout == ""
    assert not (project / "modules/domains/todo/tests/code020.py").exists()
    lock = lockfile.read(project / "release.lock")
    assert lock.release == "0.2.1" and lock.rollback_of == "0.2.0" and lock.restored_from == "0.1.0"
    assert lock.modules == {"domains/todo": "0.1.0", "shells/cli": "0.1.0"}
    assert lock.contracts == {"todo-service": "0.1.0"}
    assert "release/v0.2.1" in tags(project)
    parents = git(project, "log", "-1", "--format=%P", "main").stdout.split()
    assert len(parents) == 2
    first, second = (git(project, "rev-parse", p).stdout.strip() for p in (parents[1] + "~1", parents[1]))
    assert lock.verified_by == f"modules/integration/tests @ {first} (passed=1, skipped=0)"
    assert git(project, "show", "--name-only", "--format=", first).stdout.split().count("release.lock") == 0
    assert git(project, "show", "--name-only", "--format=", second).stdout.split() == ["release.lock"]
    assert git(project, "branch", "--show-current").stdout.strip() == "main"


def test_rollback_gate_failure_writes_no_lock(project: Path, capsys):
    release_020(project)
    lock_before = (project / "release.lock").read_text(encoding="utf-8")
    # 在目标发布的节点 tag 上埋一个失败测试，恢复后关卡必然不通过
    git(project, "tag", "-d", "domains/todo/v0.1.0")
    git(project, "switch", "-q", "--detach", "release/v0.1.0")
    write(project, "modules/domains/todo/tests/checktodo.py", "def test_todo():\n    assert False\n")
    commit(project, "test: poison")
    git(project, "tag", "domains/todo/v0.1.0")
    git(project, "switch", "-q", "main")
    assert run(project, "rollback", "domains/todo", "--to", "0.1.0", "--with", "shells/cli", "--yes") == 1
    assert "未写 release.lock" in capsys.readouterr().err
    assert git(project, "branch", "--show-current").stdout.strip() == "rollback/domains-todo-0.1.0"
    assert (project / "release.lock").read_text(encoding="utf-8") == lock_before
    assert git(project, "log", "-1", "--format=%s").stdout.strip().startswith("chore(rollback): restore")


def test_rollback_unknown_version_refused(project: Path, capsys):
    release_010(project)
    assert run(project, "rollback", "domains/todo", "--to", "9.9.9", "--yes") == 1
    assert "没有发布记录" in capsys.readouterr().err


@pytest.mark.parametrize("name", ["release.py", "rollback.py", "rollback_plan.py"])
def test_no_checkout_path_restore_or_force(name: str):
    text = (SRC / "core" / name).read_text(encoding="utf-8")
    assert not re.search(r"checkout[^\n]*--", text)
    assert not re.search(r"force|--force|\"-f\"", text)
