"""Resolve pending classifications, index publications and inbox scans."""

import os
import subprocess
from pathlib import Path

try:
    from . import intake_context, intake_paths, receive_zip
    from .intake_records import current_receipts, fingerprint, read, receipts, scope_path, source_key, token
    from .intake_snapshot import inventory, path_ignored
except ImportError:
    import intake_context
    import intake_paths
    import receive_zip
    from intake_records import current_receipts, fingerprint, read, receipts, scope_path, source_key, token
    from intake_snapshot import inventory, path_ignored

INTAKE_SECTION = "## 资料收件\n\n| 路径 | 内容 | 何时读 | 状态 | 负责 |\n|---|---|---|---|---|"


def publication_paths(ctx, ident):
    folder = scope_path(ctx, "publications", token(ident))
    intake_context.private(folder)
    return sorted(folder.glob("*.json"))


def classification_path(ctx, ident):
    return scope_path(ctx, "classifications", token(ident) + ".json")


def classification(ctx, ident):
    path = classification_path(ctx, ident)
    return read(path) if path.exists() or path.is_symlink() else None


def classification_policy(value):
    status = value["status"] if value else "unclassified"
    ownership = value.get("ownership", "assigned" if status == "classified" else "pending") if value else "pending"
    sharing = value.get("sharing") if value else None
    return (
        status,
        ownership,
        sharing or ("eligible" if status == "classified" and ownership == "assigned" else "awaiting_permission"),
    )


def worktree_target(ctx):
    path = intake_context.git(ctx.root, "rev-parse", "--path-format=absolute", "--git-dir").stdout.rstrip(b"\n")
    gitdir = Path(os.fsdecode(path)).resolve(strict=True)
    root_info, git_info = ctx.root.stat(), gitdir.stat()
    return {
        "root": str(ctx.root),
        "root_identity": [root_info.st_dev, root_info.st_ino],
        "gitdir": str(gitdir),
        "gitdir_identity": [git_info.st_dev, git_info.st_ino],
    }


def index_section(text):
    if INTAKE_SECTION not in text:
        return None
    prefix, remainder = text.split(INTAKE_SECTION, 1)
    tail = remainder.splitlines(keepends=True)
    count = 1
    while count < len(tail) and tail[count].startswith("|"):
        count += 1
    return prefix, [line.strip() for line in tail[1:count]], "".join(tail[count:])


def index_row_key(line):
    return line.split("|", 2)[1].strip()


def publication_basis(value, topic):
    if not value or topic not in value["topics"]:
        return None
    members = sorted(member["path"] for member in value.get("members", []) if topic in member["topics"])
    return fingerprint([classification_policy(value), members])


def publication_status(ctx, record, target):
    if record.get("target") != target:
        return "open_target"
    if record.get("classification_basis") != publication_basis(classification(ctx, record["id"]), record["topic"]):
        return "drifted"
    if record["status"] != "published":
        return record["status"]
    try:
        for key in ("source", "summary", "topic_index", "index"):
            relative = Path(record["paths"][key])
            if relative.is_absolute():
                return "drifted"
            file = intake_context.absolute(ctx.root / relative)
            if not file.is_file():
                return "drifted"
            if key in {"source", "summary"}:
                if receive_zip.digest(file) != record["digests"][key]:
                    return "drifted"
                continue
            section = index_section(file.read_text(encoding="utf-8"))
            if section is None:
                return "drifted"
            actual = section[1]
            for expected in record["rows"][key]:
                matches = [line for line in actual if index_row_key(line) == index_row_key(expected)]
                if matches != [expected]:
                    return "drifted"
    except (KeyError, OSError, ValueError):
        return "drifted"
    return "published"


def followup(ctx, heads, rows, target):
    pending, entries = [], []
    for row in rows:
        ident = row["id"]
        journals = {p.stem: read(p) for p in publication_paths(ctx, ident)}
        statuses = {topic: publication_status(ctx, journal, target) for topic, journal in journals.items()}
        unfinished = sorted(topic for topic, status in statuses.items() if status == "pending")
        drifted = sorted(topic for topic, status in statuses.items() if status == "drifted")
        pending.extend({"id": ident, "topic": topic} for topic in unfinished)
        if heads[row["origin"]]["id"] != ident and not (unfinished or drifted):
            continue
        classified = classification(ctx, ident)
        status, ownership, sharing = classification_policy(classified)
        topics = sorted(set(classified["topics"])) if classified else []
        published = sorted(topic for topic, status in statuses.items() if status == "published")
        other = sorted(topic for topic, status in statuses.items() if status == "open_target")
        remaining = sorted(set(topics) - set(published))
        available = set(remaining) - set(other)
        if sharing == "private" and not drifted:
            next_step = "private_only"
        elif drifted:
            next_step = "review_publication"
        elif unfinished:
            next_step = "resume"
        elif not topics:
            next_step = "classify"
        elif not available and set(remaining) & set(other):
            next_step = "open_target"
        elif available:
            next_step = "await_permission" if sharing == "awaiting_permission" else "publish"
        elif ownership == "pending":
            next_step = "resolve_ownership"
        elif status == "pending":
            next_step = "classify"
        else:
            next_step = "complete"
        entries.append(
            {
                "id": ident,
                "status": status,
                "ownership": ownership,
                "sharing": sharing,
                "next": next_step,
                "topics": topics,
                "published_topics": published,
                "pending_topics": remaining,
                "other_worktree_topics": other,
                "drifted_topics": drifted,
            }
        )
    return entries, pending


def scan(ctx, path=None):
    inbox = intake_context.absolute(ctx.inbox)
    gap = None
    if inbox == ctx.default_inbox:
        intake_context.private(inbox.parent)
        intake_context.private(inbox)
    elif not inbox.exists():
        gap, inbox = "项目约定的投递目录不存在", ctx.default_inbox
    else:
        try:
            intake_paths.protected_directory(ctx.root, inbox)
        except ValueError as exc:
            gap, inbox = str(exc), ctx.default_inbox
    candidates = [Path(path)] if path else sorted(inbox.iterdir()) if inbox.is_dir() else []
    if not path and inbox == ctx.root / intake_paths.RAW:
        candidates = [candidate for candidate in candidates if candidate.name != ".gitignore"]
    if len(candidates) > receive_zip.MAX_ENTRIES:
        raise ValueError("投递队列超出盘点条目上限，请按路径单独检查")
    pending, blocked = [], []
    rows = list(receipts(ctx))
    heads = current_receipts(rows)
    explicit_origin = None
    for candidate in candidates:
        try:
            source = intake_context.source_scope(ctx, candidate)
            origin = source_key(source)
            if path:
                explicit_origin = origin
            states = inventory(source)[2]
            path_ignored(ctx, source, states)
            if fingerprint(states) != heads.get(origin, {}).get("snapshot"):
                pending.append(str(source))
        except (OSError, ValueError) as exc:
            blocked.append({"path": str(candidate), "reason": str(exc)})
    if path:
        rows = [row for row in rows if row["origin"] == explicit_origin]
    entries, index_pending = followup(ctx, heads, rows, worktree_target(ctx)) if rows else ([], [])
    return {
        "inbox": str(inbox),
        "previous_inbox": str(ctx.default_inbox) if inbox != ctx.default_inbox and ctx.default_inbox.is_dir() else None,
        "region": ctx.node or "root",
        "layout_notice": intake_paths.layout_notice(ctx.root, ctx.base, ctx.node or "root"),
        "pending": pending,
        "blocked": blocked,
        "index_pending": index_pending,
        "followup": entries,
        "gap": gap,
        "write_blocked": ctx.problem or None,
        "models": 0,
    }


def hook_notice(start, root):
    """Entry shared by trusted local hooks. Show counts only, with no model calls or writes."""
    if not (root / ".git").exists():
        return ""
    try:
        context = intake_context.worktree_context(start)
        if context.root != root:
            return ""
        result = scan(context)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.SubprocessError):
        return ""
    pending, blocked, indexes = (len(result[k]) for k in ("pending", "blocked", "index_pending"))
    actionable = sum(
        entry["next"] in {"classify", "await_permission", "publish", "review_publication", "resolve_ownership"}
        for entry in result["followup"]
    )
    if not (pending or blocked or indexes or actionable or result["gap"]):
        return ""
    return (
        f"本区资料投递 {pending} 件，待处理 {actionable} 件，受阻 {blocked} 件，待修索引 {indexes} 份。"
        "使用 devkit intake scan 查看；收件和发布须有当前写权。"
    )
