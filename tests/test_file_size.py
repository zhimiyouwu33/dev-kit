"""用户全局规则：每个 Python 文件不超过 250 行（施工方多次超出，用测试守住）。"""

from __future__ import annotations

from conftest import REPO

LIMIT = 250


def test_python_files_stay_within_limit():
    files = [p for d in ("src", "tests") for p in (REPO / d).rglob("*.py") if "templates" not in p.parts]
    over = {
        str(p.relative_to(REPO)): n for p in files if (n := len(p.read_text(encoding="utf-8").splitlines())) > LIMIT
    }
    assert not over, f"超过 {LIMIT} 行：{over}"
