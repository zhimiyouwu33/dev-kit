"""用户私有的反馈草稿，按项目和 Git 公共目录归属。"""

import contextlib
import fcntl
import hashlib
import json
import os
import re
import subprocess
import tempfile
import uuid
from pathlib import Path

from devkit import __version__
from devkit.core.project import find_root


def atomic(path, text):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        try:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            Path(stream.name).unlink(missing_ok=True)
            raise
    os.replace(stream.name, path)


class Store:
    def __init__(self, root):
        root = Path(root).resolve(strict=True)
        git = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=root, text=True, capture_output=True
        )
        identity = Path(git.stdout.strip()).resolve() if git.returncode == 0 else find_root(root)
        stat = identity.stat()
        self.project_identity = f"{stat.st_dev}:{stat.st_ino}"
        key = hashlib.sha256(os.fsencode(identity)).hexdigest()
        state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state").expanduser()
        if not state.is_absolute():
            raise ValueError("XDG_STATE_HOME 需要绝对路径")
        self.directory = state / "devkit/feedback" / key
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)

    @contextlib.contextmanager
    def lock(self):
        with (self.directory / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def path(self, ident):
        if not re.fullmatch("[a-f0-9]{32}", ident):
            raise ValueError("反馈编号无效")
        return self.directory / (ident + ".md")

    def load(self, ident):
        lines = self.path(ident).read_text(encoding="utf-8").split("\n", 6)
        if len(lines) != 7 or lines[2] != "```json" or lines[4] != "```":
            raise ValueError("反馈记录格式有误")
        record = json.loads(lines[3])
        if record["id"] != ident:
            raise ValueError("记录编号不符")
        return {**record, "description": lines[6]}

    def save(self, record):
        meta = record.copy()
        description = meta.pop("description")
        text = json.dumps(meta, ensure_ascii=False)
        atomic(self.path(record["id"]), f"# 反馈 {record['id']}\n\n```json\n{text}\n```\n\n{description}")

    def add(self, text, owner, kind, pending=False):
        if not text.strip():
            raise ValueError("请输入反馈内容")
        record = dict(id=uuid.uuid4().hex, description=text, owner=owner, kind=kind, version=__version__, state="draft")
        if pending:
            record["assistant_status"] = "pending"
        self.save(record)
        return record

    def policy(self):
        path = self.directory / "policy.json"
        return json.loads(path.read_text()) if path.exists() else {}

    def configure(self, value):
        atomic(self.directory / "policy.json", json.dumps(value))
