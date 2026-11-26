"""devkit release：验收通过后写 release.lock、提交并打 tag（ADR 0010，Q12 发布前人工确认）。"""

from __future__ import annotations

import contextlib
import datetime
import io
import json
import re
import sys
from pathlib import Path

from devkit.core import brownfield, lockfile
from devkit.runtime import (
    brownfield_gate,
    commitmsg_check,
    contracts_check,
    design_gate,
    docs_lint,
    ownership,
    run_tests,
    tree_to_mermaid,
)
from devkit.runtime import git_assist_lib as lib
from devkit.runtime import git_assist_ops as ops

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
CHANGELOG_RE = re.compile(r"^## \[(\d+\.\d+\.\d+)\]", re.M)
NOT_NODES = ("integration",)


def discover_nodes(root: Path) -> dict[str, str | None]:
    """节点路径 -> CHANGELOG 里第一个带版本号的标题（没有则 None）。"""
    base = root / "modules"
    out: dict[str, str | None] = {}
    for p in sorted(base.rglob("CHANGELOG.md")) if base.is_dir() else []:
        parts = p.parent.relative_to(base).parts
        if not parts or any(x.startswith("_") for x in parts) or parts[0] in NOT_NODES:
            continue
        m = CHANGELOG_RE.search(p.read_text(encoding="utf-8"))
        out["/".join(parts)] = m[1] if m else None
    return out


def contract_versions(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in contracts_check.contract_files(root):
        head, _ = contracts_check.parse_contract(p.read_text(encoding="utf-8"))
        if head:
            out[p.stem] = contracts_check.fmt(head)
    return out


def _run_quiet(fn, argv: list[str]) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        code = fn(argv)
    return code, buf.getvalue()


def gate(root: Path, restored_ownership: str | None = None) -> tuple[list[str], str]:
    """运行发布检查，返回失败说明和共同用例的实测记录。"""
    revision = lib.head(root)
    scope = run_tests.INTEGRATION_SCOPE
    r = ["--root", str(root)]
    checks = [
        ("测试", run_tests.main, [*r, "--", f"--ignore={scope}"]),
        ("文档检查", docs_lint.main, r),
        ("契约检查", contracts_check.main, r),
        ("拆分树检查", tree_to_mermaid.main, [*r, "--check"]),
    ]
    problems: list[str] = []
    if design_gate.storage(root).exists() or (root / design_gate.LAYOUT).is_file():
        try:
            design_gate.check_delivery(root, revision)
        except (ValueError, KeyError, OSError) as exc:
            problems.append(f"设计联合验收未通过：{exc}")
    for name, fn, argv in checks:
        code, out = _run_quiet(fn, argv)
        if code != 0:
            tail = [x for x in out.splitlines() if x.strip()][-3:]
            problems += [f"{name}未通过：", *["  " + x for x in tail]]
    verified = ""
    if not (root / scope).is_dir():
        problems.append(f"缺少共同验收目录 {scope}")
    else:
        result = run_tests.run(root, [scope], case_scope=scope)
        counts = result.counts
        if result.code or not counts or counts["passed"] < 1 or counts["errors"] or counts["failures"]:
            problems += [f"共同验收测试未通过（{scope}，至少需要一个实际通过的用例）：", *result.lines]
        else:
            verified = f"{scope} @ {revision} (passed={counts['passed']}, skipped={counts['skipped']})"
    records = brownfield_gate.store(root)
    approval_file = records / "approval.json"
    tracked = ownership.present(root, revision, [ownership.CONFIG])
    if (tracked or (records / "source.json").exists()) and not approval_file.is_file():
        problems.append("存量项目缺少本机批准记录，请先运行 devkit brownfield approve 和 verify")
    elif approval_file.exists():
        try:
            approval = json.loads(approval_file.read_text())
            passed, logs = brownfield.run_approved_journey(root, revision, approval, restored_ownership)
            verified += f" | {approval['scope']} @ {revision} (passed={passed}, approval={approval['revision']})"
            print("\n".join(logs))
        except (ValueError, TypeError, KeyError, OSError) as exc:
            problems.append(f"存量项目的旧旅程验收未通过：{exc}")
    if lib.head(root) != revision or not lib.is_clean(root):
        problems.append("受验提交或工作区已变化，请核对改动并重新验收")
    return problems, verified


def precheck(root: Path) -> list[str]:
    problems = []
    branch = lib.git("branch", "--show-current", cwd=root).stdout.strip()
    if branch != "main":
        problems.append(f"当前分支是 {branch or '游离 HEAD'}，必须在 main 上操作")
    if not lib.is_clean(root):
        problems.append("工作区不干净，先提交或清理")
    return problems


def parse_nodes_opt(text: str | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for part in (text or "").split(","):
        if part.strip():
            node, _, ver = part.partition("=")
            out[node.strip().strip("/")] = ver.strip()
    return out


def node_versions(root: Path, override: dict[str, str]) -> tuple[dict[str, str], list[str]]:
    found = discover_nodes(root)
    errors = [
        f"--nodes 里的 {n} 是集成节点，不单独发布版本（ADR 0010），去掉即可"
        if n.split("/")[0] in NOT_NODES
        else f"--nodes 里的节点 {n} 不存在"
        for n in override
        if n not in found
    ]
    errors += [f"--nodes 里 {n} 的版本 {v} 不是 X.Y.Z" for n, v in override.items() if not SEMVER.match(v)]
    versions: dict[str, str] = {}
    for node, changelog in found.items():
        ver = override.get(node) or changelog
        if ver:
            versions[node] = ver
        else:
            errors.append(f"节点 {node} 的 CHANGELOG.md 没有带版本号的标题，请补上或用 --nodes")
    return versions, errors


def tag_plan(root: Path, versions: dict[str, str]) -> tuple[list[str], list[str]]:
    """返回 (要打的节点 tag, 冲突说明)：tag 已存在但节点目录与当前不同则冲突。"""
    new, conflicts = [], []
    try:
        current = ownership.load(root, "HEAD")
    except ValueError as exc:
        return [], [str(exc)]
    for node, ver in versions.items():
        tag = f"{node}/v{ver}"
        if not lib.ref_exists(f"refs/tags/{tag}", root):
            new.append(tag)
            if current is not None and node not in current:
                conflicts.append(f"节点 {node} 没有登记存量写域")
            continue
        try:
            tagged = ownership.load(root, tag)
            before = ownership.roots(tagged, node)
            after = ownership.roots(current, node)
        except ValueError as exc:
            conflicts.append(str(exc))
            continue
        if (
            set(before) != set(after)
            or lib.git("--literal-pathspecs", "diff", "--quiet", tag, "HEAD", "--", *after, cwd=root).returncode
        ):
            conflicts.append(f"tag {tag} 已存在，但 {node} 的版本路径或内容已变化，请先升节点版本")
    return new, conflicts


def refuse(title: str, lines: list[str]) -> int:
    print("\n".join([title, *lines]), file=sys.stderr)
    return 1


def commit_lock(root: Path, message: str, paths: list[str]) -> str | None:
    """提交指定路径；返回错误说明，成功返回 None（用 git log 核实）。"""
    bad = commitmsg_check.check_message(message)
    if bad:
        return f"提交信息不合格：{bad}"
    before = lib.head(root)
    if paths and lib.git("--literal-pathspecs", "add", "--", *paths, cwd=root).returncode:
        return "无法暂存发布文件"
    r = lib.git("commit", "-m", message, cwd=root)
    if r.returncode != 0:
        return "提交失败：" + " ".join(lib.tail(r))
    log = lib.git("log", "-1", "--format=%H%n%s", cwd=root).stdout.splitlines()
    if not log or log[0] == before or log[1:] != [message]:
        return "提交未能核实（HEAD 未变化或首行不符）"
    return None


def release(root: Path, version: str, nodes_opt: str | None, yes: bool) -> int:
    if not SEMVER.match(version):
        return lib.fail(f"拒绝：版本 {version} 不是 X.Y.Z")
    if lib.ref_exists(f"refs/tags/release/v{version}", root):
        return lib.fail(f"拒绝：release/v{version} 已存在")
    problems = precheck(root)
    if problems:
        return refuse("拒绝发布：", problems)
    problems, verified = gate(root)
    versions, errors = node_versions(root, parse_nodes_opt(nodes_opt))
    new_tags, conflicts = tag_plan(root, versions)
    problems += errors + conflicts
    if problems:
        return refuse("拒绝发布：", problems)
    lock = lockfile.Lock(
        release=version,
        date=datetime.date.today().isoformat(),
        contracts=contract_versions(root),
        modules=versions,
        verified_by=verified,
    )
    tags = [*new_tags, f"release/v{version}"]
    print(f"发布计划 {version}：\n--- release.lock ---\n{lockfile.render(lock)}--- 将打的 tag ---")
    print("\n".join(tags))
    if not yes:
        print("未加 --yes，只打印计划，没有改动。确认后加 --yes 再执行。")
        return 1
    lockfile.write(root / lockfile.LOCK_NAME, lock)
    err = commit_lock(root, f"chore(release): {version}", [lockfile.LOCK_NAME])
    if err:
        # 不留半成品：把 release.lock 恢复成上一次提交里的样子
        lib.git("restore", "--staged", "--worktree", "--", lockfile.LOCK_NAME, cwd=root)
        return lib.fail("发布失败：" + err, "release.lock 已恢复为提交前的内容")
    for name in tags:
        code = ops.tag(root, name, f"release {version}" if name.startswith("release/") else None)
        if code != 0:
            return code
    return 0
