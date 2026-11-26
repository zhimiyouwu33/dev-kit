"""验证正式版原件及旧项目安装规范时的索引登记。"""

import hashlib
import json
from pathlib import Path

import pytest
from conftest import REPO

from devkit.cli import main
from devkit.core.engineering_index import registered_index

TEMPLATE = REPO / "src/devkit/templates/project"
UPSTREAM = Path("toolkit/upstream/mattpocock")
# v1.3.2 完整收录的文件名与内容摘要（不含 Kit 自己的来源说明）。
RELEASE_DIGEST = "c1453459c3b88a6125b5a480bbf6e215a09754405b44a242d7af20f980b514d2"


@pytest.mark.parametrize("root", [REPO, TEMPLATE])
def test_pinned_engineering_sources(root):
    original = root / UPSTREAM
    h = hashlib.sha256()
    for path in sorted(p for p in original.rglob("*") if p.is_file() and p.name != "SOURCE.md"):
        rel = path.relative_to(original).as_posix()
        h.update(rel.encode() + b"\0" + hashlib.sha256(path.read_bytes()).digest())
    assert h.hexdigest() == RELEASE_DIGEST


@pytest.mark.parametrize("custom", [b"", b"\n## Project notes\n\nkeep these notes\n"])
def test_register_engineering_preserves_existing_index(custom):
    template = (TEMPLATE / "docs/INDEX.md").read_bytes()
    existing = b"".join(line for line in template.splitlines(keepends=True) if b"docs/engineering.md" not in line)
    existing = (existing + custom).replace(b"\n", b"\r\n")
    registered = registered_index(existing, template)
    lines = registered.splitlines(keepends=True)
    assert sum(b"docs/engineering.md" in line for line in lines) == 1
    assert b"".join(line for line in lines if b"docs/engineering.md" not in line) == existing
    assert registered_index(registered, template) == registered


def test_adopt_done_and_legacy_manifest_keep_custom_rule(tmp_path):
    project = tmp_path / "prior"
    rule = "docs/engineering.md"
    doc = project / rule
    doc.parent.mkdir(parents=True)
    custom = "本项目的设计约定。\n"
    doc.write_text(custom)
    assert main(["adopt", str(project), "--name", "prior"]) == 0
    assert main(["adopt", "--root", str(project), "--done", rule]) == 0
    assert main(["upgrade", "--root", str(project)]) == 0
    assert doc.read_text() == custom
    # 早期 --done 记录了工作副本哈希，三方合并仍须信任保存的上游基线。
    mf = project / ".devkit/manifest.json"
    state = json.loads(mf.read_text())
    state["files"][rule]["sha256"] = hashlib.sha256(doc.read_bytes()).hexdigest()
    mf.write_text(json.dumps(state))
    assert main(["upgrade", "--root", str(project)]) == 0
    assert doc.read_text() == custom


def test_upgrade_preserves_linked_index_on_first_rule_install(tmp_path):
    project = tmp_path / "legacy"
    assert main(["init", str(project), "--name", "legacy"]) == 0
    mf = project / ".devkit/manifest.json"
    state = json.loads(mf.read_text())
    rule = "docs/engineering.md"
    del state["files"][rule]
    mf.write_text(json.dumps(state))
    (project / rule).unlink()
    index = project / "docs/INDEX.md"
    original = index.read_text()
    old_index = "".join(line for line in original.splitlines(keepends=True) if rule not in line)
    maintained = project / "maintained-index.md"
    maintained.write_text(old_index)
    index.unlink()
    index.symlink_to(maintained)
    for options in (["--dry-run"], []):
        assert main(["upgrade", "--root", str(project), *options]) == 1
        assert maintained.read_text() == old_index
        assert not (project / rule).exists()
