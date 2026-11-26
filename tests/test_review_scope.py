"""评审核对固定提交的写域，并枚举提交与工作区各层的变动。"""

from __future__ import annotations

from pathlib import Path

from conftest import git, run_script
from test_spawn_prompt import prepare


def review(repo: Path, base: str, node: str = "kernel", root: Path | None = None):
    return run_script(repo, "review_scope.py", "--root", str(root or repo), "--base", base, "--node", node)


def commit(repo: Path, message: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD").stdout.strip()


def test_scope_accepts_bound_paths_and_lists_all_layers_in_linked_worktree(repo: Path):
    prepare(repo)
    (repo / "docs/architecture/ownership.toml").write_text('[nodes.kernel]\npaths = ["src/kernel"]\n')
    source = repo / "src/kernel"
    source.mkdir(parents=True)
    for name in ("committed.txt", "unstaged.txt"):
        (source / name).write_text("base\n")
    base = commit(repo, "chore: bind existing source")
    worktree = repo.parent / "kernel-review"
    git(repo, "worktree", "add", "--detach", str(worktree), base)
    (worktree / "src/kernel/committed.txt").write_text("changed\n")
    commit(worktree, "feat(kernel): update source")
    (worktree / "modules/kernel/staged.txt").write_text("staged\n")
    git(worktree, "add", "modules/kernel/staged.txt")
    (worktree / "src/kernel/unstaged.txt").write_text("changed\n")
    (worktree / "src/kernel/new file.txt").write_text("untracked\n")
    (worktree / "ignore.pyc").touch()
    index = Path(git(worktree, "rev-parse", "--path-format=absolute", "--git-path", "index").stdout.strip())
    index_before = index.stat().st_mtime_ns, index.read_bytes()

    result = review(repo, base, root=worktree)

    assert result.returncode == 0, result.stderr
    assert "允许写域：modules/kernel、src/kernel" in result.stdout
    for path in (
        "src/kernel/committed.txt",
        "modules/kernel/staged.txt",
        "src/kernel/unstaged.txt",
        "src/kernel/new file.txt",
    ):
        assert f"范围内 {path!r}" in result.stdout
    assert "ignore.pyc" not in result.stdout
    assert "变动路径 4 项，越界 0 项" in result.stdout
    assert (index.stat().st_mtime_ns, index.read_bytes()) == index_before
    assert not (repo / "toolkit/scripts/__pycache__").exists()


def test_scope_rejects_renames_and_cancellation_using_only_base_ownership(repo: Path):
    prepare(repo)
    config = repo / "docs/architecture/ownership.toml"
    config.write_text('[nodes.kernel]\npaths = ["src/kernel"]\n')
    (repo / "src/kernel").mkdir(parents=True)
    outside = repo / "src/kernel-extra"
    outside.mkdir()
    for name in ("committed-name.txt", "staged-name.txt", "cancel.txt", "reverted.txt"):
        (outside / name).write_text(f"base {name}\n")
    base = commit(repo, "chore: bind only kernel")
    config.write_text('[nodes.kernel]\npaths = ["src/kernel", "src/kernel-extra"]\n')
    git(repo, "mv", "src/kernel-extra/committed-name.txt", "src/kernel/committed-name.txt")
    (outside / "reverted.txt").write_text("changed\n")
    commit(repo, "test: widen scope in reviewed commit")
    git(repo, "mv", "src/kernel-extra/staged-name.txt", "src/kernel/staged-name.txt")
    (outside / "reverted.txt").write_text("base reverted.txt\n")
    (outside / "cancel.txt").write_text("staged\n")
    git(repo, "add", "src/kernel-extra/cancel.txt")
    (outside / "cancel.txt").write_text("base cancel.txt\n")
    (outside / "untracked.txt").write_text("untracked\n")

    result = review(repo, base)

    assert result.returncode == 1, result.stderr
    assert "允许写域：modules/kernel、src/kernel\n" in result.stdout
    for name in ("committed-name.txt", "staged-name.txt"):
        assert f"范围内 'src/kernel/{name}'" in result.stdout
        assert f"越界 'src/kernel-extra/{name}'" in result.stdout
    for name in ("cancel.txt", "reverted.txt", "untracked.txt"):
        assert f"越界 'src/kernel-extra/{name}'" in result.stdout
    assert "越界 'docs/architecture/ownership.toml'" in result.stdout
    assert "变动路径 8 项，越界 6 项" in result.stdout


def test_scope_uses_default_module_path_without_an_ownership_file(repo: Path):
    prepare(repo)
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    result = review(repo, base)
    assert result.returncode == 0, result.stderr
    assert "允许写域：modules/kernel" in result.stdout
    assert "变动路径 0 项，越界 0 项" in result.stdout


def test_scope_rejects_moving_refs_and_nodes_added_after_base(repo: Path):
    prepare(repo)
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    tree = repo / "docs/architecture/tree.md"
    tree.write_text(tree.read_text() + "| outsider | 领域 | 说明 | | integ/outsider | |\n")
    commit(repo, "test: add node after dispatch")

    for revision in ("main", base[:12]):
        result = review(repo, revision)
        assert result.returncode == 2
        assert "完整提交 SHA" in result.stderr
    result = review(repo, base, "outsider")
    assert result.returncode == 2
    assert f"节点 outsider 没有登记在基点 {base} 的拆分树" in result.stderr


def test_scope_rejects_commit_outside_current_history(repo: Path):
    prepare(repo)
    git(repo, "switch", "-qc", "unrelated")
    (repo / "README.md").write_text("other branch\n")
    unrelated = commit(repo, "test: another branch")
    git(repo, "switch", "-q", "main")

    result = review(repo, unrelated)

    assert result.returncode == 2
    assert "不是当前 HEAD" in result.stderr
