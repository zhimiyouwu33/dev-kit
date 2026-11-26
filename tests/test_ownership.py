"""旧项目写域经真实 Git 对象、公开派发/接回、发版及回退验证。"""

from pathlib import Path

import pytest
from conftest import git, run_script
from git_fixtures import FEAT, NODE, commit_all, ga, rev, write
from test_release_rollback import project as project  # fixture
from test_release_rollback import run, set_version
from test_spawn import prepare

from devkit.runtime import brownfield_gate, ownership


def config(root: Path, mapping: dict[str, list[str]]):
    write(root, ownership.CONFIG, ownership.render(mapping))
    index = root / "docs/INDEX.md"
    if ownership.CONFIG not in index.read_text():
        with index.open("a") as stream:
            stream.write(f"| {ownership.CONFIG} | 节点写域 | 接回旧项目时 | 有效 | 2026-11-26 |\n")


@pytest.mark.parametrize("bad", ["../x", "a/../b", "/x", "a//b", "contracts/api", ".git/test", "toolkit/scripts"])
def test_rejects_invalid_binding(bad):
    with pytest.raises(ValueError):
        ownership.validate({"kernel": [bad]})


def test_overlaps_and_prefixes():
    ownership.validate({"a": ["legacy/mod"], "b": ["legacy/mod2"]})
    with pytest.raises(ValueError, match="碰撞"):
        ownership.validate({"a/b-c": [], "a-b/c": []})
    for sample in (
        {"a": ["legacy"], "b": ["legacy/mod"]},
        {"a": ["legacy"], "a/b": ["other"]},
        {"a": ["Legacy/a"], "b": ["legacy/A"]},
    ):
        with pytest.raises(ValueError, match="重叠"):
            ownership.validate(sample)


def enroll(repo: Path):
    import shutil

    prepare(repo)
    # 夹具在同一地域里建立叶节点，父子写域的冲突另测。
    shutil.rmtree(repo / "modules/domains/billing/invoices")
    tree = repo / "docs/architecture/tree.md"
    tree.write_text("".join(x for x in tree.read_text().splitlines(True) if "invoices" not in x))
    config(repo, {NODE: ["legacy/mod", "tests/billing"], "kernel": ["legacy/mod2"]})
    write(repo, "legacy/mod/rate", "1\n")
    write(repo, "legacy/mod2/rate", "2\n")
    write(
        repo,
        "tests/billing/test_rate.py",
        "from pathlib import Path\ndef test_rate(): assert Path('legacy/mod/rate').is_file()\n",
    )
    commit_all(repo, "chore: bind paths")
    # 单独测派发接线，真实基线的执行在 brownfield 命令测试中覆盖。
    sha = rev(repo, "HEAD")
    approval = dict(revision=sha, blueprint="fixture", ownership="fixture", decision="BF-1", scope=NODE, journey="demo")
    brownfield_gate.save(brownfield_gate.store(repo) / "approval.json", approval)
    brownfield_gate.save(
        brownfield_gate.receipt(repo, sha), {**approval, "approval_revision": sha, "passed": 1, "state": "passed"}
    )
    return sha


def test_spawn_needs_exact_baseline_even_with_force(repo):
    old = enroll(repo)
    write(repo, "legacy/mod/rate", "3\n")
    commit_all(repo, "fix: change old behavior")
    assert run_script(repo, "spawn.py", NODE, "--force").returncode == 1
    assert not rev(repo, "HEAD") == old
    assert not git(repo, "branch", "--list", FEAT).stdout.strip()


def test_region_cannot_drop_the_main_ownership_policy(repo):
    enroll(repo)
    git(repo, "switch", "-c", "integ/domains-billing")
    (repo / ownership.CONFIG).unlink()
    commit_all(repo, "chore: remove ownership")
    git(repo, "switch", "main")
    result = run_script(repo, "spawn.py", NODE, "--force")
    assert result.returncode == 1 and "写域不一致" in result.stderr
    assert not git(repo, "branch", "--list", FEAT).stdout.strip()


def test_commit_and_receive_legacy_paths(repo):
    sha = enroll(repo)
    result = run_script(repo, "spawn.py", NODE)
    assert result.returncode == 0 and "legacy/mod" in result.stdout, result.stderr
    wt = repo.parent / "proj-wt/domains-billing"
    assert f"Codex：在 {wt} 启动" in result.stdout
    assert "run_tests.py -- modules/domains/billing tests/billing" in result.stdout
    write(wt, "tests/billing/marker", "test fixture")
    git(wt, "mv", "legacy/mod/rate", "legacy/mod2/item")
    assert ga(repo, "checkpoint", NODE, "-m", "fix: rename rate")[0] == 1
    assert (wt / "legacy/mod2/item").is_file()
    git(wt, "mv", "legacy/mod2/item", "legacy/mod/rate")
    write(wt, "legacy/mod/rate", "3\n")
    (wt / "legacy/mod/ref").symlink_to("../../contracts")
    assert ga(repo, "checkpoint", NODE, "-m", "fix: change rate")[0] == 1
    (wt / "legacy/mod/ref").unlink()
    assert ga(repo, "checkpoint", NODE, "-m", "fix: change rate")[0] == 0
    assert ga(repo, "integrate", NODE, "--to-main")[0] == 1 and rev(repo, "integ/domains-billing") == sha
    assert ga(repo, "integrate", NODE)[0] == 0
    assert git(repo, "show", "integ/domains-billing:legacy/mod/rate").stdout == "3\n"
    trusted = rev(repo, "integ/domains-billing")
    write(wt, "legacy/mod2/manual", "manual commit outside")
    commit_all(wt, "chore: manual precommit")
    assert ga(repo, "integrate", NODE)[0] == 1 and rev(repo, "integ/domains-billing") == trusted


def test_symlink_in_binding_is_rejected(repo):
    (repo / "legacy").symlink_to("contracts")
    config(repo, {"kernel": ["legacy/service"]})
    commit_all(repo, "chore: bad root")
    with pytest.raises(ValueError, match="符号链接"):
        ownership.load(repo, "HEAD")


def test_release_and_rollback_legacy_source_after_move(project):
    first = {"domains/todo": ["legacy/todo"], "shells/cli": ["app/cli"]}
    config(project, first)
    write(project, "legacy/todo/code.txt", "old product\n")
    write(project, "app/cli/entry.txt", "cli\n")
    commit_all(project, "feat: first product")
    assert run(project, "release", "0.1.0", "--yes") == 0
    (project / "engine").mkdir()
    git(project, "mv", "legacy/todo", "engine/todo")
    config(project, {**first, "domains/todo": ["engine/todo"]})
    commit_all(project, "refactor: move code")
    assert run(project, "release", "0.2.0", "--yes") == 1
    assert not git(project, "tag", "--list", "release/v0.2.0").stdout.strip()
    set_version(project, "0.2.0", prev=("0.1.0",))
    write(project, "engine/todo/code.txt", "new product\n")
    commit_all(project, "feat: second product")
    assert run(project, "release", "0.2.0", "--yes") == 0
    write(project, "legacy/todo/replacement.txt", "different owner\n")
    commit_all(project, "feat: reuse former path")
    assert run(project, "rollback", "domains/todo", "--to", "0.1.0", "--with", "shells/cli", "--yes") == 1
    assert (project / "legacy/todo/replacement.txt").read_text() == "different owner\n"
    git(project, "rm", "legacy/todo/replacement.txt")
    commit_all(project, "chore: retire replacement")
    assert run(project, "rollback", "domains/todo", "--to", "0.1.0", "--with", "shells/cli", "--yes") == 0
    assert ownership.load(project, "HEAD") == first
    assert (project / "legacy/todo/code.txt").read_text() == "old product\n"
    assert not (project / "engine/todo/code.txt").exists()
