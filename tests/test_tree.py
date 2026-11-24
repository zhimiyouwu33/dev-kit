"""沙箱步骤 3：合法拆分树生成依赖图；领域互依、外壳被依赖、成环被拦截。"""
from __future__ import annotations

from pathlib import Path

import pytest

from conftest import run_script

HEADER = """# 拆分树

- 版本：v0.1
- 状态：已确认

## 节点
| 节点 | 类型 | 职责（一句话） | 依赖契约 | 分支 | 负责 Agent |
|---|---|---|---|---|---|
"""

VALID = [
    ("kernel", "内核", ""),
    ("domains/billing", "领域", "kernel ^0.1"),
    ("domains/catalog", "领域", "kernel ^0.1"),
    ("shells/cli", "外壳", "kernel ^0.1、domains/billing ^0.1"),
    ("integration", "集成", "全部"),
]


def write_tree(proj: Path, rows: list[tuple[str, str, str]]) -> Path:
    body = "".join(f"| {n} | {t} | 职责 | {d} | integ/x | |\n" for n, t, d in rows)
    path = proj / "docs/architecture/tree.md"
    path.write_text(HEADER + body, encoding="utf-8")
    return path


def check(proj: Path):
    return run_script(proj, "tree_to_mermaid.py", "--check")


def test_valid_tree_passes_and_generates_diagram(proj: Path):
    write_tree(proj, VALID)
    r = check(proj)
    assert r.returncode == 0, r.stderr
    assert "5 个节点" in r.stdout
    r = run_script(proj, "tree_to_mermaid.py")
    assert r.returncode == 0, r.stderr
    mmd = (proj / "docs/diagrams/containers.mmd").read_text(encoding="utf-8")
    assert "domains_billing" in mmd and "kernel" in mmd


def _replace(rows, node, deps):
    return [(n, t, deps if n == node else d) for n, t, d in rows]


BROKEN = {
    "domain-to-domain": _replace(VALID, "domains/catalog", "kernel ^0.1、domains/billing ^0.1"),
    "shell-depended-on": _replace(VALID, "domains/catalog", "kernel ^0.1、shells/cli ^0.1"),
    "cycle": _replace(VALID, "kernel", "domains/billing ^0.1"),
    "unknown-dependency": _replace(VALID, "domains/catalog", "kernel ^0.1、domains/ghost ^0.1"),
}


@pytest.mark.parametrize("case", list(BROKEN))
def test_rule_violation_is_blocked(proj: Path, case: str):
    write_tree(proj, BROKEN[case])
    r = check(proj)
    assert r.returncode == 1
    assert r.stderr.strip(), "应在 stderr 说明违规原因"
