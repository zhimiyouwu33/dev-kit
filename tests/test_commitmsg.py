"""提交信息首行校验：合法、不合法与 git 自动生成的信息。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from devkit.runtime import commitmsg_check as cm

GOOD = [
    "feat(domains/billing): add csv export",
    "fix: handle empty input",
    "merge: feat/domains-billing into integ/domains",
    "docs(kernel): update spec\n\nbody text",
    "Merge branch 'feat/x' into main",
    "fixup! feat: add x",
    "squash! fix(a-b): y",
    "# comment first\nchore: tidy",
]
BAD = [
    "",
    "add csv export",
    "feature: add csv export",
    "feat(Domains/Billing): add",
    "feat(domains billing): add",
    "feat(): add",
    "feat:add",
    "feat: ",
    "Feat: add",
    "merge branch x",
]


@pytest.mark.parametrize("msg", GOOD)
def test_good_messages(msg: str):
    assert cm.check_message(msg) is None


@pytest.mark.parametrize("msg", BAD)
def test_bad_messages(msg: str):
    assert cm.check_message(msg)


def test_script_mode(tmp_path: Path):
    f = tmp_path / "msg"
    script = Path(cm.__file__)
    f.write_text("feat(a): ok\n", encoding="utf-8")
    assert subprocess.run([sys.executable, str(script), str(f)]).returncode == 0
    f.write_text("nope\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(script), str(f)], capture_output=True, text=True)
    assert r.returncode == 1 and "不合格" in r.stderr
