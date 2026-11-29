"""Read release evidence from GitHub or a fixed local Git object database."""

import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import quote

from devkit.core.update_source import COMMIT

SLUG = "zhimiyouwu33/workflow-kit"
REGISTRY = "docs/handoff/versions.json"
MAX_ARTIFACT = 64 * 1024 * 1024
VERSION_LINE = re.compile(rb"""^__version__\s*=\s*["']([^"']+)["']\s*$""", re.M)


class EvidenceUnavailable(ValueError):
    pass


class EvidenceMissing(EvidenceUnavailable):
    pass


def object_id(value):
    if not isinstance(value, str) or not re.fullmatch(COMMIT, value):
        raise ValueError("缺少完整 Git 对象号")
    return value


def version_at(origin, pin):
    matches = VERSION_LINE.findall(origin.blob(pin, "src/devkit/__init__.py"))
    if len(matches) != 1:
        raise ValueError("无法读取提交中的唯一 Kit 版本")
    return matches[0].decode()


class Local:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        if self.git("rev-parse", "--show-toplevel").decode().strip() != str(self.root):
            raise ValueError("--repository 需要 Kit Git 工作树根目录")

    def git(self, *args, missing=False):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            env=env,
            capture_output=True,
            timeout=20,
        )
        if result.returncode:
            error = EvidenceMissing if missing else EvidenceUnavailable
            raise error(f"本地 Git 对象不可读（{args[0]}）")
        return result.stdout

    def head(self):
        return object_id(self.git("rev-parse", "--verify", "HEAD^{commit}").decode().strip())

    def blob(self, pin, path):
        return self.git("cat-file", "blob", f"{object_id(pin)}:{path}", missing=True)

    def tree(self, pin):
        return object_id(self.git("rev-parse", "--verify", object_id(pin) + "^{tree}").decode().strip())

    def ancestor(self, before, after):
        self.git("merge-base", "--is-ancestor", object_id(before), object_id(after))

    def files(self, pin):
        raw = self.git("ls-tree", "-rz", object_id(pin), "--", "src/devkit")
        observed = {}
        for row in raw.decode().split("\0"):
            if not row:
                continue
            identity, path = row.split("\t", 1)
            mode, kind, oid = identity.split()
            if "__pycache__" in Path(path).parts or path.endswith(".pyc"):
                continue
            if kind != "blob" or mode not in {"100644", "100755"}:
                raise ValueError(f"包源码含非普通文件 {path}")
            observed[path.removeprefix("src/")] = object_id(oid)
        return observed

    def tags(self):
        rows = (
            self.git("for-each-ref", "--format=%(refname:strip=2) %(objecttype) %(objectname)", "refs/tags")
            .decode()
            .splitlines()
        )
        return {tag: {"type": kind, "sha": pin} for tag, kind, pin in (row.split() for row in rows)}

    def peel(self, tag, ref):
        return object_id(self.git("rev-parse", "--verify", object_id(ref["sha"]) + "^{commit}").decode().strip())


class Github:
    def api(self, path, *, paginate=False, accept="application/vnd.github+json"):
        argv = ["gh", "api", "--hostname", "github.com", "-H", f"Accept: {accept}"]
        if paginate:
            argv += ["--paginate", "--slurp"]
        try:
            result = subprocess.run(
                [*argv, f"repos/{SLUG}/{path}"],
                capture_output=True,
                timeout=20,
                check=False,
                env={
                    **os.environ,
                    "GH_PROMPT_DISABLED": "1",
                    "GH_NO_UPDATE_NOTIFIER": "1",
                    "GH_NO_EXTENSION_UPDATE_NOTIFIER": "1",
                },
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise EvidenceUnavailable(f"GitHub 查询未完成（{type(exc).__name__}）") from exc
        if result.returncode:
            status = re.search(rb"HTTP (\d{3})", result.stderr)
            code = int(status[1]) if status else None
            raise EvidenceUnavailable(
                f"GitHub 查询失败（HTTP {code}）" if code else "GitHub 查询失败（请核对访问权限）"
            )
        return result.stdout

    def data(self, path, **kwargs):
        return json.loads(self.api(path, **kwargs))

    def head(self):
        return object_id(self.data("git/ref/heads/main")["object"]["sha"])

    def blob(self, pin, path):
        return self.api(f"contents/{quote(path)}?ref={object_id(pin)}", accept="application/vnd.github.raw+json")

    def tree(self, pin):
        return object_id(self.data(f"git/commits/{object_id(pin)}")["tree"]["sha"])

    def ancestor(self, before, after):
        result = self.data(f"compare/{object_id(before)}...{object_id(after)}")
        if result["status"] not in {"identical", "ahead"}:
            raise ValueError("登记提交的 Git 谱系不一致")

    def files(self, pin):
        tree = self.data(f"git/trees/{self.tree(pin)}?recursive=1")
        if tree.get("truncated"):
            raise EvidenceUnavailable("GitHub 源码树响应被截断")
        observed = {}
        for entry in tree["tree"]:
            path = entry["path"]
            if not path.startswith("src/devkit/") or entry["type"] == "tree":
                continue
            if "__pycache__" in Path(path).parts or path.endswith(".pyc"):
                continue
            if entry["type"] != "blob" or entry["mode"] not in {"100644", "100755"}:
                raise ValueError(f"包源码含非普通文件 {path}")
            observed[path.removeprefix("src/")] = object_id(entry["sha"])
        return observed

    def releases(self):
        pages = self.data("releases?per_page=100", paginate=True)
        if not isinstance(pages, list) or not all(
            isinstance(page, list) and all(isinstance(item, dict) for item in page) for page in pages
        ):
            raise EvidenceUnavailable("GitHub Release 分页结构无效")
        return [release for page in pages for release in page]

    def tags(self):
        refs = self.data("git/matching-refs/tags/")
        return {row["ref"].removeprefix("refs/tags/"): row["object"] for row in refs}

    def peel(self, tag, ref):
        for _ in range(8):
            oid = object_id(ref["sha"])
            if ref["type"] == "commit":
                return oid
            if ref["type"] != "tag":
                break
            ref = self.data(f"git/tags/{oid}")["object"]
        raise ValueError(f"标签 {tag} 无法解析为提交")

    def asset(self, asset):
        if (
            type(asset.get("size")) is not int
            or not 0 < asset["size"] <= MAX_ARTIFACT
            or type(asset.get("id")) is not int
            or asset["id"] <= 0
            or asset.get("state") != "uploaded"
        ):
            raise ValueError("Release wheel 的状态或大小无效")
        raw = self.api(f"releases/assets/{asset['id']}", accept="application/octet-stream")
        if len(raw) != asset["size"]:
            raise ValueError("Release wheel 下载内容与公布大小不同")
        return raw
