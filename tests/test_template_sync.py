"""本项目自己的规范文档与包内模板必须一致，避免产品模板悄悄落后（2026-11-25 发现 NAMING.md 漂移）。"""

from __future__ import annotations

import pytest
from conftest import REPO

from devkit.core.manifest import classify

TEMPLATE = REPO / "src" / "devkit" / "templates" / "project"


@pytest.mark.parametrize("rel", ["docs/NAMING.md", "docs/STYLE.md", "docs/engineering.md"])
def test_convention_docs_match_template(rel: str):
    assert (REPO / rel).read_bytes() == (TEMPLATE / rel).read_bytes(), f"{rel} 与模板不一致，改一处要同步另一处"
    assert classify(rel) == "merge"
