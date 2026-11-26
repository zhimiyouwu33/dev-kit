"""存量项目的基线回执仅在本机 Git 元数据中有效，绑定完整提交。"""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path


def store(root: Path) -> Path:
    common = subprocess.check_output(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=root, text=True
    ).strip()
    return Path(common) / "devkit" / "brownfield"


def receipt(root: Path, revision: str) -> Path:
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", revision):
        raise ValueError("回执需要完整提交")
    return store(root) / "baselines" / (revision + ".json")


def save(path: Path, value: dict):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    os.replace(stream.name, path)


def check_baseline(root: Path, revision: str) -> str | None:
    try:
        record = json.loads(receipt(root, revision).read_text())
        approval = json.loads((store(root) / "approval.json").read_text())
        if (
            record["approval_revision"] == approval["revision"]
            and all(record.get(k) == approval[k] for k in ("blueprint", "ownership", "decision", "scope", "journey"))
            and record["revision"] == revision
            and record["passed"] > 0
            and record["state"] == "passed"
            and record["blueprint"]
        ):
            return None
    except (ValueError, KeyError, OSError, TypeError):
        pass
    return f"缺少当前提交 {revision} 的已批准蓝图和非空存量基线，请运行 devkit brownfield verify"
