"""Read a fixed candidate as data. Never import the candidate or invoke its build backend."""

import hashlib
import io
import json
import re
import subprocess
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlsplit

from devkit.core import upgrade_worker
from devkit.core.manifest import project_path
from devkit.core.update_source import run
from devkit.core.upgrade_plan import plan_upgrade


@dataclass(frozen=True)
class Package:
    folder: Path
    version: str
    payload: str

    def plan(self, root):
        upgrade_worker.guard_inputs(root)
        plan = plan_upgrade(
            root,
            template_dir=self.folder / "templates/project",
            new_version=self.version,
            lang_root=self.folder / "templates/lang",
            runtime_dir=self.folder / "runtime",
        )
        return upgrade_worker.describe(plan)


def package(target, folder):
    pkg = folder / "devkit"
    files = {}

    def take(name, data):
        if "__pycache__" in Path(name).parts or name.endswith(".pyc"):
            return
        path = project_path(pkg, name)
        if "devkit/" + name in files:
            raise ValueError("制品包含重复路径")
        files["devkit/" + name] = hashlib.sha256(data).hexdigest()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    target.spec()
    if target.kind == "wheel":
        with zipfile.ZipFile(target.url) as wheel:
            for name in wheel.namelist():
                if name.startswith("devkit/") and not name.endswith("/"):
                    take(name[7:], wheel.read(name))
    else:
        url = urlsplit(target.url)
        repo = Path(unquote(url.path)) if url.scheme == "file" else folder / "source.git"
        if url.scheme != "file":
            run("git", "init", "--bare", str(repo))
            run("git", "-C", str(repo), "fetch", "--depth=1", target.url, target.pin)
        data = subprocess.check_output(["git", "-C", str(repo), "archive", target.pin + ":src/devkit"])
        with tarfile.open(fileobj=io.BytesIO(data)) as archive:
            for entry in archive:
                if entry.isdir():
                    continue
                if not entry.isfile():
                    raise ValueError(f"候选包包含特殊文件 {entry.name}")
                take(entry.name, archive.extractfile(entry).read())
    versions = re.findall(r"""^__version__\s*=\s*["']([^"']+)["']\s*$""", (pkg / "__init__.py").read_text(), re.M)
    if len(versions) != 1:
        raise ValueError("无法从静态候选读取唯一版本")
    return Package(pkg, versions[0], hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest())
