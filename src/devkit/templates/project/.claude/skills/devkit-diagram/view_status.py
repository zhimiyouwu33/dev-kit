"""核对既有视图的输入和产物。0 可复用，1 已变化，2 无法核对。"""

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()


def check(manifest, repo, revision, tool):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    commit = git(repo, "rev-parse", "--verify", "--end-of-options", revision + "^{commit}")
    if not isinstance(data, dict) or not all(isinstance(data.get(k), dict) and data[k] for k in ("inputs", "files")):
        raise ValueError("缺少有效的输入或产物记录")
    if git(tool, "rev-parse", "HEAD") != data["renderer_commit"] or git(tool, "status", "--porcelain"):
        return False
    for name, blob in data["inputs"].items():
        if git(repo, "rev-parse", "--verify", f"{commit}:{name}") != blob:
            return False
    for name, expected in data["files"].items():
        p = (manifest.parent / name).resolve()
        if not p.is_relative_to(manifest.parent.resolve()):
            raise ValueError("产物路径越出视图目录")
        if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            return False
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--tool", type=Path, default=Path.home() / ".local/share/devkit/tools/archify-3.3.2")
    args = parser.parse_args()
    try:
        fresh = check(args.manifest, args.repo, args.revision, args.tool)
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as error:
        print(f"无法核对视图：{error}", file=sys.stderr)
        sys.exit(2)
    print("已有产物可复用" if fresh else "输入或产物已变化")
    sys.exit(0 if fresh else 1)
