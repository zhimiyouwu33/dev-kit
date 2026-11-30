"""从根 CHANGELOG.md 登记变更或生成固定候选的发布说明。"""

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ENTRY = re.compile(r"^- (.+) <!-- ([a-z0-9-]+)@([0-9a-f]{40,64}) -->$", re.MULTILINE)
VERSION = re.compile(r"\d+\.\d+\.\d+(?:(?:a|b|rc)\d+)?")


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


def ancestor(first, last):
    result = subprocess.run(["git", "merge-base", "--is-ancestor", first, last], check=False)
    if result.returncode > 1:
        raise ValueError("无法核对候选父链")
    return result.returncode == 0


def section(body, name):
    pattern = rf"^## {re.escape(name)}(?: - \d{{4}}-\d{{2}}-\d{{2}})?[ \t]*$"
    matches = list(re.finditer(pattern, body, re.MULTILINE))
    if len(matches) != 1:
        raise ValueError("缺少或重复版本分节：" + name)
    return body[matches[0].end() :].split("\n## ", 1)[0].strip()


def add(args):
    sha = commit(args.commit)
    if not ancestor(sha, commit("HEAD")) or not re.fullmatch("[a-z0-9-]+", args.id):
        raise ValueError("无效的变更编号或实现提交")
    if not args.text.strip() or "<!--" in args.text or len(args.text.splitlines()) != 1:
        raise ValueError("说明须为一段文字")
    path = Path(git("rev-parse", "--show-toplevel")) / "CHANGELOG.md"
    lock = path.with_name(".devkit-notes.lock")
    with lock.open("x"):
        try:
            body = path.read_text() if path.exists() else "# 更新说明\n\n## 未发布\n"
            section(body, "未发布")
            entry = f"- {args.text} <!-- {args.id}@{sha} -->"
            known = [line for line in body.splitlines() if f"<!-- {args.id}@" in line]
            if known == [entry]:
                return
            if known:
                raise ValueError("已有同编号的其他说明，请核对")
            body = re.sub(r"^## 未发布$", lambda m: m[0] + "\n\n" + entry, body, count=1, flags=re.MULTILINE)
            with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as output:
                output.write(body)
            os.chmod(output.name, (path.stat().st_mode & 0o777) if path.exists() else 0o644)
            os.replace(output.name, path)
        finally:
            lock.unlink()


def draft(args):
    sha = commit(args.candidate)
    body = git("show", sha + ":CHANGELOG.md")
    if args.version:
        if not VERSION.fullmatch(args.version):
            raise ValueError("版本必须为 X.Y.Z 或 a、b、rc 预发行版本")
        notes = section(body, "[" + args.version + "]")
        if not notes:
            raise ValueError("该版本说明为空")
        for match in ENTRY.finditer(notes):
            if not ancestor(match[3], sha):
                raise ValueError("变更不属于候选")
        print(re.sub(r" <!-- [a-z0-9-]+@[0-9a-f]{40,64} -->", "", notes))
        return
    base = commit(args.base)
    if not ancestor(base, sha):
        raise ValueError("上次版本不在候选父链")
    for line in section(body, "未发布").splitlines():
        if not line.strip():
            continue
        match = ENTRY.fullmatch(line)
        if not match:
            raise ValueError("未发布条目缺少来源：" + line)
        if ancestor(match[3], sha) and not ancestor(match[3], base):
            print("- " + match[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    a = sub.add_parser("add")
    for name in ("id", "commit", "text"):
        a.add_argument("--" + name, required=True)
    a.set_defaults(run=add)
    d = sub.add_parser("draft")
    group = d.add_mutually_exclusive_group(required=True)
    group.add_argument("--base")
    group.add_argument("--version")
    d.add_argument("--candidate", default="HEAD")
    d.set_defaults(run=draft)
    args = parser.parse_args()
    try:
        args.run(args)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
