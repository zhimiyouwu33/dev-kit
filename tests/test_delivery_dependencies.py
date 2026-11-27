"""Exercise check, dispatch and historical rollback against the same consumer declaration."""

import subprocess
import sys

import pytest
from brownfield_fixture import commit, put
from dispatch_fixture import approve_dispatch
from test_release_rollback import project, release_020  # noqa: F401
from test_spawn import prepare


def test_dependency_matrix(project):  # noqa: F811
    root = project
    release_020(root)
    contract = root / "contracts/todo-service.md"
    contract.write_text(contract.read_text().replace("0.2.0", "1.0.0"))
    spec = "modules/shells/cli/spec/SPEC.md"

    def cli(*args):
        proc = subprocess.run(
            [sys.executable, "-m", "devkit", *args, "--root", str(root)], text=True, capture_output=True
        )
        return proc.returncode, proc.stdout + proc.stderr

    for declaration, check_code, rollback_consumer in (
        ("契约 todo-service ^9.0", "K005", None),
        ("契约 todo-service v9.0", "K005", None),
        ("- 契约 todo-service ^9.0", "K001", True),
        ("- requires: todo-service ^9.0", "K001", True),
        ("- requires: todo-service ^1.0", "", True),
        ("- 契约 todo-service ^1.0", "", True),
        ("无", "", False),
        ("无\n## 示例\n契约 todo-service ^9.0 用于文档里示意", "", False),
    ):
        put(root, spec, f"# 使用方\n## 依赖\n{declaration}\n")
        commit(root, "test: exercise dependency syntax")
        for argv in (("contracts", "check"), ("spawn", "shells/cli", "--dry-run")):
            rc, output = cli(*argv)
            assert rc == int(bool(check_code)), output
            assert check_code in output
            if check_code == "K005":
                assert spec in output and declaration in output
        rc, output = cli("rollback", "domains/todo", "--to", "0.1.0")
        if rollback_consumer is None:
            assert rc == 1 and all(key in output for key in ("K005", spec, declaration)), output
        else:
            assert rc == 1 and ("shells/cli" in output) == rollback_consumer, output
            assert ("依赖闭包还包含" if rollback_consumer else "未加 --yes，只打印计划") in output


@pytest.mark.parametrize("line", ["契约 todo-service ^9.0", "- requires: todo-service ^1.0", "无"])
def test_formal_dispatch(repo, line):
    prepare(repo)
    node = "domains/billing"
    spec = f"modules/{node}/spec/SPEC.md"
    put(repo, "contracts/todo-service.md", "# Contract\n- 版本：1.0.0\n- 提供方：kernel\n")
    heading = "# Billing\n- 状态：已确认\n检查固定契约并保留本区写域。\n\n## 依赖\n"
    bad = line.startswith("契约")
    put(repo, spec, heading + ("无" if bad else line) + "\n")
    commit(repo, "docs: pin the consumer declaration")
    approve_dispatch(repo)
    if bad:
        put(repo, spec, heading + line + "\n")
        commit(repo, "docs: introduce malformed version requirement")
    proc = subprocess.run(
        [sys.executable, "-m", "devkit", "spawn", node, "--root", str(repo)], capture_output=True, text=True
    )
    assert proc.returncode == int(bad), proc.stderr
    tree = repo.parent / (repo.name + "-wt") / "domains-billing"
    assert tree.exists() == (not bad)
    if bad:
        assert all(field in proc.stderr for field in (spec, "K005", line))
