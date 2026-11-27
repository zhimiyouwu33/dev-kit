"""Validate shared summary plans and render content for an authorized topic."""

import re
import stat

from devkit.runtime import intake_context, intake_queue, intake_records, ownership, receive_zip

TOPIC = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+){0,2}")

FORBIDDEN = {
    "final",
    "new",
    "newest",
    "latest",
    "old",
    "copy",
    "tmp",
    "temp",
    "backup",
    "untitled",
    "misc",
    "other",
    "stuff",
    "draft",
    "v2",
    "v3",
}

PUB_KEYS = ("source", "summary", "topic_index", "index")


def validate_document(value, context, source):
    if (
        not isinstance(value, dict)
        or set(value) - {"share"} != {"topic", "title", "summary", "expected"}
        or ("share" in value and value["share"] is not True)
    ):
        raise ValueError("发布计划需要 topic、title、summary、expected，可用 share=true 明确批准共享")
    topic, title, text, expected = (value[k] for k in ("topic", "title", "summary", "expected"))
    valid_topic(topic)
    if not isinstance(title, str) or not title.strip() or len(title) > 120 or re.search(r"[\x00-\x1f|<>]", title):
        raise ValueError("标题需要是有效单行文字")
    if not isinstance(text, str) or not text.strip() or len(text) > 100_000:
        raise ValueError("共享摘要需要明确提供")
    if any(path in title or path in text for path in (source["source"], str(context.state_root))):
        raise ValueError("共享摘要含私有投递或归档路径")
    if not isinstance(expected, dict) or set(expected) != set(PUB_KEYS) or expected["index"] is None:
        raise ValueError("expected 需要上级 INDEX 完整摘要和所有目标文件的预期摘要或 null")
    for key in PUB_KEYS:
        if expected[key] is not None:
            intake_records.token(expected[key])


def valid_topic(topic):
    if not isinstance(topic, str) or not TOPIC.fullmatch(topic) or set(topic.split("-")) & FORBIDDEN:
        raise ValueError("专题需要符合项目命名规则")
    return topic


def nested_git(path, region):
    marker = path / ".git"
    try:
        mode = marker.lstat().st_mode
    except FileNotFoundError:
        return False
    # Some hosts mount an empty read-only .git in the working directory.
    # Only the registered node itself can have this inert placeholder.
    if path == region and stat.S_ISDIR(mode) and not mode & 0o222:
        return next(marker.iterdir(), None) is not None
    return True


def target_paths(ctx, ident, topic):
    root = ctx.root
    base = root / "modules" / ctx.node if ctx.node else root
    upper = base / "INDEX.md" if ctx.node else root / "docs/INDEX.md"
    notes = base / "research/notes" if ctx.node else root / "docs/research/notes"
    topic_dir = notes / topic
    source_dir = topic_dir / ("intake-" + ident)
    path_map = {
        "source": source_dir / "SOURCE.md",
        "summary": source_dir / "summary.md",
        "topic_index": topic_dir / "INDEX.md",
        "index": upper,
    }
    ownership.check_paths(list(ctx.allowed), [path.relative_to(root).as_posix() for path in path_map.values()])
    # Do not let a parent node use its broad write root to enter a nested child or private inbox.
    for path in path_map.values():
        intake_context.absolute(path)
        if path.is_relative_to(ctx.inbox) or any(
            nested_git(p, base) for p in path.parents if p != root and p.is_relative_to(root)
        ):
            raise ValueError("发布路径进入私有投递目录或嵌套 Git 项目")
    return path_map, base, topic_dir, source_dir


def index_with_rows(text, rows):
    section = intake_queue.index_section(text)
    if section is None:
        return text.rstrip() + "\n\n" + intake_queue.INTAKE_SECTION + "\n" + "\n".join(rows) + "\n"
    prefix, original, suffix = section
    existing = {intake_queue.index_row_key(line): line for line in original}
    existing.update({intake_queue.index_row_key(line): line for line in rows})
    return prefix + intake_queue.INTAKE_SECTION + "\n" + "\n".join(sorted(existing.values())) + "\n" + suffix


def index_row(path, title, purpose, owner, status="有效"):
    return f"| `{path}` | {title} | {purpose} | {status} | {owner} |"


def path_digest(path):
    if path.exists() or path.is_symlink():
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"发布目标不是普通文件：{path.name}")
        return receive_zip.digest(path)
    return None


def journal_path(ctx, ident, topic):
    return intake_records.scope_path(ctx, "publications", intake_records.token(ident), valid_topic(topic) + ".json")


def prepare(ctx, ident, value, paths, base, topic_dir, source_dir, classification):
    expected = value["expected"]
    for key in PUB_KEYS:
        if path_digest(paths[key]) != expected[key]:
            raise ValueError(f"发布版本冲突，请保留现场并核对预期摘要：{key}")
    title, summary = value["title"].strip(), value["summary"].strip()
    topic_text = (
        paths["topic_index"].read_text(encoding="utf-8") if expected["topic_index"] else f"# {value['topic']}\n"
    )
    index_text = paths["index"].read_text(encoding="utf-8")
    owner = ctx.node or "总包"
    status, assigned, _ = intake_queue.classification_policy(classification)
    doc_status = "草稿" if status == "pending" or assigned == "pending" else "有效"
    relative = source_dir.relative_to(topic_dir)
    member_refs = [
        intake_records.fingerprint([ident, member["path"]])
        for member in classification.get("members", [])
        if value["topic"] in member["topics"]
    ]
    reference_line = "- 成员定位号：" + "、".join(f"`{ref}`" for ref in member_refs) + "\n" if member_refs else ""
    source_text = (
        f"# {title} 来源\n\n"
        f"- 状态：{doc_status}\n"
        f"- 来源号：`{ident}`\n"
        f"- 原件摘要：`{intake_records.source_record(ctx, ident)['object']}`\n"
        f"- 分类状态：{classification['status']}\n"
        f"- 归属状态：{'待定' if assigned == 'pending' else '已登记'}\n"
        f"{reference_line}"
        "- 阅读条件：共有摘要可直接读取，原件由当前资料权限域按来源号核验。\n\n"
        "[共享摘要](summary.md)\n"
    )
    rows = {
        "topic_index": [
            index_row((relative / "SOURCE.md").as_posix(), f"{title} 来源", "追溯原件时", owner, doc_status),
            index_row((relative / "summary.md").as_posix(), title, "按需阅读", owner, doc_status),
        ],
        "index": [
            index_row(
                paths["topic_index"].relative_to(base).as_posix(),
                f"{value['topic']} 资料",
                "查询专题资料时",
                owner,
            )
        ],
    }
    return {
        "source": source_text,
        "summary": f"# {title}\n\n- 状态：{doc_status}\n\n{summary}\n\n[资料来源](SOURCE.md)\n",
        "topic_index": index_with_rows(topic_text, rows["topic_index"]),
        "index": index_with_rows(index_text, rows["index"]),
    }, rows
