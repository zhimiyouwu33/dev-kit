import hashlib
import json
import shutil
from pathlib import Path

import pytest

from devkit.cli import main
from devkit.core.upgrade import apply_upgrade, plan_upgrade

PKG_TPL = Path(__file__).resolve().parents[1] / "src" / "devkit" / "templates" / "project"
NAMING = "docs/NAMING.md"
HOOK = "githooks/pre-commit"


@pytest.fixture(scope="module")
def base_proj(tmp_path_factory):
    d = tmp_path_factory.mktemp("up") / "demo"
    assert main(["init", str(d), "--name", "示例"]) == 0
    return d


@pytest.fixture
def proj(base_proj, tmp_path):
    d = tmp_path / "demo"
    shutil.copytree(base_proj, d)
    return d


@pytest.fixture
def tpl(tmp_path):
    d = tmp_path / "newtpl"
    shutil.copytree(PKG_TPL, d)
    return d


def edit(root, rel, fn):
    p = root / rel
    p.write_text(fn(p.read_text(encoding="utf-8")), encoding="utf-8")


def tree_hash(root):
    h = hashlib.sha256()
    for f in sorted(root.rglob("*")):
        if f.is_file() and ".git" not in f.relative_to(root).parts:
            h.update(f.relative_to(root).as_posix().encode() + f.read_bytes())
    return h.hexdigest()


def manifest(root):
    return json.loads((root / ".devkit/manifest.json").read_text(encoding="utf-8"))


def up(proj, tpl, **kw):
    plan = plan_upgrade(proj, template_dir=tpl, new_version="0.2.0", **kw)
    return plan, apply_upgrade(plan)
