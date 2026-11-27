"""派发提示补齐试点卡点 X5/X6/X7：提交规则、启动目录、全路径、契约清单、测试命令、项目规则优先。"""

from __future__ import annotations

import shlex
import shutil
from pathlib import Path

from conftest import git, run_script
from dispatch_fixture import approve_dispatch

TREE = """# 拆分树

- 版本：v0.1
- 状态：已确认

## 节点
| 节点 | 类型 | 职责（一句话） | 依赖契约 | 分支 | 负责 Agent |
|---|---|---|---|---|---|
| kernel | 内核 | 职责 | | integ/kernel | |
| domains/todo | 领域 | 职责 | kernel ^0.1 | integ/domains | |
"""


def prepare(repo: Path) -> None:
    (repo / "docs/architecture/tree.md").write_text(TREE, encoding="utf-8")
    for node in ["kernel", "domains/todo"]:
        shutil.copytree(repo / "modules/_node-template", repo / "modules" / node, dirs_exist_ok=True)
        # These prompt-only nodes intentionally consume no explicit contracts.
        (repo / "modules" / node / "spec/SPEC.md").write_text("# SPEC\n\n## 依赖\n无\n")
    for name in ["kernel-task-store.md", "todo-service.md", "inventory-query.md"]:
        (repo / "contracts" / name).write_text("# 契约\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "docs: add tree and contracts")
    git(repo, "tag", "-a", "skeleton/test", "-m", "skeleton")


def test_prompt_has_all_items(repo: Path):
    prepare(repo)
    base = approve_dispatch(repo)
    r = run_script(repo, "spawn.py", "domains/todo")
    assert r.returncode == 0, r.stderr
    out = r.stdout
    wt = repo.parent / "proj-wt" / "domains-todo"
    assert "不要 git commit" in out and "总包评审后提交" in out
    assert f"{wt}/modules/domains/todo" in out and f"仓库根（worktree）是 {wt}" in out
    assert "相对路径都相对仓库根" in out
    # 全流程验收发现：Claude 从节点目录启动会被拒绝访问仓库根，启动目录按工具分开
    assert f"Claude Code：在仓库根 {wt} 启动" in out
    assert f"Codex：在 {wt}/modules/domains/todo 启动" in out
    legacy = next(line for line in out.splitlines() if "Codex 施工档位 standard" in line)
    assert " -m " not in legacy and "model_reasoning_effort=medium" in legacy
    for doc in ("AGENTS.md", "memory/STATE.md", "spec/SPEC.md", "INDEX.md"):
        assert f"modules/domains/todo/{doc}" in out
    assert "本节点提供：contracts/todo-service.md；" in out
    assert "本节点消费：contracts/kernel-task-store.md" in out
    assert "inventory-query" not in out
    assert "python3 toolkit/scripts/run_tests.py -- modules/domains/todo" in out
    assert "以本项目规则为准" in out
    assert f"git show {base}:docs/engineering.md" in out


def test_engineering_reference_uses_actual_integration_revision(repo: Path):
    prepare(repo)
    unpinned = run_script(repo, "spawn.py", "kernel", "--dry-run")
    assert unpinned.returncode == 0 and ":docs/engineering.md" not in unpinned.stdout
    git(repo, "switch", "-qc", "integ/kernel")
    engineering = repo / "docs/engineering.md"
    engineering.write_text("# 基点工程规范\n", encoding="utf-8")
    git(repo, "add", "docs/engineering.md")
    git(repo, "commit", "-qm", "docs: add engineering guide")
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    git(repo, "switch", "-q", "main")
    assert not engineering.exists()

    result = run_script(repo, "spawn.py", "kernel", "--dry-run")
    assert result.returncode == 0, result.stderr
    assert f"git show {base}:docs/engineering.md" in result.stdout
    assert f"git ls-tree -r --name-only {base} -- toolkit/upstream/mattpocock/" in result.stdout
    assert f"git show {base}:<参考文件路径>" in result.stdout


def test_no_contracts_says_none(repo: Path):
    prepare(repo)
    approve_dispatch(repo)
    r = run_script(repo, "spawn.py", "kernel")
    assert r.returncode == 0, r.stderr
    assert "本节点消费：无" in r.stdout
    assert "本节点提供：contracts/kernel-task-store.md" in r.stdout


def test_explicit_dependency_and_provider_override_filename(repo: Path):
    prepare(repo)
    (repo / "contracts/inventory-query.md").write_text("# 契约\n- 版本：1.0.0\n- 提供方：kernel\n")
    (repo / "modules/domains/todo/spec/SPEC.md").write_text("# SPEC\n## 依赖\n- 契约 inventory-query ^1.0\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "docs: specify dependency")
    r = run_script(repo, "spawn.py", "domains/todo", "--dry-run")
    assert r.returncode == 0 and "本节点消费：contracts/inventory-query.md" in r.stdout
    assert "kernel-task-store" not in r.stdout
    assert "OMEGA" not in r.stdout and "rtk" not in r.stdout


def test_codex_launch_uses_dispatched_revision(repo: Path):
    prepare(repo)
    config = repo / "toolkit/agents.toml"
    config.write_text('[dispatch]\nnode_tier="custom"\n[tiers.custom.codex]\nmodel="example-model"\neffort="high"\n')
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "chore: configure node model")
    config.write_text("invalid TOML")
    result = run_script(repo, "spawn.py", "kernel", "--dry-run")
    assert result.returncode == 0, result.stderr
    command = next(
        line.split("启动命令：")[1] for line in result.stdout.splitlines() if "Codex 施工档位 custom" in line
    )
    assert shlex.split(command) == [
        "codex",
        "-C",
        str(repo.parent / "proj-wt/kernel/modules/kernel"),
        "-m",
        "example-model",
        "-c",
        "model_reasoning_effort=high",
    ]
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "test: malformed configuration")
    result = run_script(repo, "spawn.py", "kernel")
    assert result.returncode == 1 and "agents.toml 配置无效" in result.stderr
    assert not git(repo, "branch", "--list", "integ/kernel").stdout


def test_claude_only_legacy_tier_can_still_dispatch(repo: Path):
    prepare(repo)
    (repo / "toolkit/agents.toml").write_text('[tiers.standard.claude]\nmodel = "sonnet"\n')
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "test: legacy Claude tier")
    approve_dispatch(repo)
    result = run_script(repo, "spawn.py", "kernel")
    assert result.returncode == 0, result.stderr
    command = next(line.partition("启动命令：")[2] for line in result.stdout.splitlines() if "启动命令：" in line)
    assert shlex.split(command) == ["codex", "-C", str(repo.parent / "proj-wt/kernel/modules/kernel")]
