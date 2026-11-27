"""Classify private sources and publish only explicitly selected summaries."""

import hashlib
import re

from devkit.runtime import intake_context, ownership, receive_zip
from devkit.runtime import intake_store as store
from devkit.runtime.atomic_files import atomic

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
CLASS_KEYS = {"status", "topics", "types", "areas", "uses", "unread", "questions"}
INDEX_HEAD = "| 路径 | 内容 | 何时读 | 状态 | 负责 |\n|---|---|---|---|---|"
SECTION = "## 资料收件"


def validate_document(value, context, source):
    if not isinstance(value, dict) or set(value) != {"topic", "title", "summary", "expected"}:
        raise ValueError("发布计划只接受 topic、title、summary、expected")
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
            store.token(expected[key])


def valid_topic(topic):
    if not isinstance(topic, str) or not TOPIC.fullmatch(topic) or set(topic.split("-")) & FORBIDDEN:
        raise ValueError("专题需要符合项目命名规则")
    return topic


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
            (p / ".git").exists() for p in path.parents if p != root and p.is_relative_to(root)
        ):
            raise ValueError("发布路径进入私有投递目录或嵌套 Git 项目")
    return path_map, base, topic_dir, source_dir


def index_with_rows(text, rows):
    marker = SECTION + "\n\n" + INDEX_HEAD
    if marker not in text:
        return text.rstrip() + "\n\n" + marker + "\n" + "\n".join(rows) + "\n"
    prefix, remainder = text.split(marker, 1)
    tail = remainder.splitlines(keepends=True)
    count = 1
    while count < len(tail) and tail[count].startswith("|"):
        count += 1
    existing = {line.split("|", 2)[1].strip(): line.strip() for line in tail[1:count]}
    existing.update({line.split("|", 2)[1].strip(): line for line in rows})
    return prefix + marker + "\n" + "\n".join(sorted(existing.values())) + "\n" + "".join(tail[count:])


def index_row(path, title, purpose, owner):
    return f"| `{path}` | {title} | {purpose} | 有效 | {owner} |"


def path_digest(path):
    if path.exists() or path.is_symlink():
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"发布目标不是普通文件：{path.name}")
        return receive_zip.digest(path)
    return None


def journal_path(ctx, ident, topic):
    return store.scope_path(ctx, "publications", store.token(ident), valid_topic(topic) + ".json")


def classified_path(ctx, ident):
    return store.scope_path(ctx, "classifications", store.token(ident) + ".json")


def classify(ctx, ident, value, owner):
    if (
        not isinstance(value, dict)
        or set(value) - {"members"} != CLASS_KEYS
        or value["status"] not in {"pending", "classified"}
        or any(not isinstance(value[key], list) for key in CLASS_KEYS - {"status"})
        or any(
            not isinstance(entry, str) or not entry.strip()
            for key in ("topics", "types", "areas", "uses")
            for entry in value[key]
        )
    ):
        raise ValueError("分类应包括 status、topics、types、areas、uses、unread、questions")
    with store.lock_context(ctx, owner) as active:
        row = store.source_record(active, ident)
        paths = {p["path"] for p in row["members"]}
        classification_lists = {"topics", "types", "areas", "uses"}
        members = value.get("members", [])
        if not isinstance(members, list):
            raise ValueError("members 需要来源成员的列表")
        seen = set()
        for member in members:
            if (
                not isinstance(member, dict)
                or set(member) != {"path", *classification_lists}
                or member["path"] not in paths
                or member["path"] in seen
                or any(
                    not isinstance(member[key], list)
                    or any(not isinstance(entry, str) or entry not in value[key] for entry in member[key])
                    for key in classification_lists
                )
            ):
                raise ValueError("成员分类须引用原件路径和来源已登记的分类")
            seen.add(member["path"])
        if any(
            not isinstance(item, dict)
            or set(item) != {"path", "reason"}
            or item["path"] not in paths
            or not isinstance(item["reason"], str)
            or not item["reason"].strip()
            for item in value["unread"]
        ):
            raise ValueError("未读项需要原件成员 path 和 reason")
        if any(
            not isinstance(item, dict)
            or set(item) != {"question", "recommendation", "impact"}
            or any(not isinstance(text, str) or not text.strip() for text in item.values())
            for item in value["questions"]
        ):
            raise ValueError("待裁决项需要 question、recommendation 和 impact")
        if not set(map(store.canonical, row["analysis"]["unread"])) <= set(map(store.canonical, value["unread"])):
            raise ValueError("分类应保留程序已登记的未读边界")
        path = classified_path(active, ident)
        store.directory(path.parent)
        store.write(path, value)
        return {"id": ident, "classification": value}


def describe(ctx, row):
    ident = row["id"]
    classified = classified_path(ctx, ident)
    return {
        **row,
        "classification": store.read(classified) if classified.is_file() else None,
        "publications": {p.stem: store.read(p)["status"] for p in store.publication_paths(ctx, ident)},
        "member_locations": [
            {**member, "ref": store.fingerprint([ident, member["path"]])} for member in row["members"]
        ],
    }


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
    relative = source_dir.relative_to(topic_dir)
    member_refs = [
        store.fingerprint([ident, member["path"]])
        for member in classification.get("members", [])
        if value["topic"] in member["topics"]
    ]
    reference_line = "- 成员定位号：" + "、".join(f"`{ref}`" for ref in member_refs) + "\n" if member_refs else ""
    source_text = (
        f"# {title} 来源\n\n"
        "- 状态：有效\n"
        f"- 来源号：`{ident}`\n"
        f"- 原件摘要：`{store.source_record(ctx, ident)['object']}`\n"
        f"- 分类状态：{classification['status']}\n"
        f"{reference_line}"
        "- 阅读条件：共有摘要可直接读取，原件由当前资料权限域按来源号核验。\n\n"
        "[共享摘要](summary.md)\n"
    )
    return {
        "source": source_text,
        "summary": f"# {title}\n\n- 状态：有效\n\n{summary}\n\n[资料来源](SOURCE.md)\n",
        "topic_index": index_with_rows(
            topic_text,
            [
                index_row((relative / "SOURCE.md").as_posix(), f"{title} 来源", "追溯原件时", owner),
                index_row((relative / "summary.md").as_posix(), title, "按需阅读", owner),
            ],
        ),
        "index": index_with_rows(
            index_text,
            [
                index_row(
                    paths["topic_index"].relative_to(base).as_posix(), f"{value['topic']} 资料", "查询专题资料时", owner
                ),
            ],
        ),
    }


def apply(ctx, path, record, paths):
    for key in PUB_KEYS:
        raw = record["files"][key]
        new = digest_text(raw)
        current = path_digest(paths[key])
        if current != new and current != record["expected"][key]:
            raise ValueError(f"索引待修，目标内容已有变化，请保留两个版本：{key}")
    for key in PUB_KEYS:
        target = intake_context.absolute(paths[key])
        raw = record["files"][key]
        current = path_digest(target)
        if current != digest_text(raw):
            if current != record["expected"][key]:
                raise ValueError(f"发布期间出现并发编辑，索引待修：{key}")
            target.parent.mkdir(parents=True, exist_ok=True)
            atomic(target, raw)
        if path_digest(target) != digest_text(raw):
            raise ValueError(f"发布未通过文件回读，索引待修：{key}")
    record.update(status="published")
    store.write(path, record)
    return {
        "id": record["id"],
        "topic": record["topic"],
        "status": record["status"],
        "paths": {key: target.relative_to(ctx.root).as_posix() for key, target in paths.items()},
    }


def digest_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def publish(ctx, ident, value, owner, *, topic=None):
    with store.lock_context(ctx, owner) as active:
        source = store.source_record(active, ident)
        store.verify(active, ident)
        if value is not None:
            validate_document(value, active, source)
            return publish_topic(active, ident, value["topic"], value)
        topics = [topic] if topic else [p.stem for p in store.publication_paths(active, ident)]
        if not topics:
            raise ValueError("没有待续的发布回执")
        results = [publish_topic(active, ident, entry, None) for entry in topics]
        return results[0] if len(results) == 1 else {"id": ident, "publications": results}


def publish_topic(ctx, ident, topic, value):
    path = journal_path(ctx, ident, topic)
    paths, base, topic_dir, source_dir = target_paths(ctx, ident, topic)
    record = store.read(path) if path.exists() or path.is_symlink() else None
    plan = store.fingerprint(value) if value is not None else None
    if record and (record["id"] != ident or record["topic"] != topic):
        raise ValueError("发布回执与来源号或专题不符")
    if record and (plan is None or record["plan"] == plan):
        if record["status"] == "published":
            return {
                "id": ident,
                "topic": topic,
                "status": "published",
                "paths": {key: target.relative_to(ctx.root).as_posix() for key, target in paths.items()},
            }
        return apply(ctx, path, record, paths)
    if value is None:
        raise ValueError("没有待续的发布回执")
    if record and record["status"] != "published":
        raise ValueError("已有待续的不同计划，请保留计划并核对冲突")
    classification_path = classified_path(ctx, ident)
    if not classification_path.is_file():
        raise ValueError("发布前请先运行 devkit intake classify")
    classification = store.read(classification_path)
    if classification["status"] != "classified" or topic not in classification["topics"]:
        raise ValueError("发布前需要将资料分类，并登记拟发布专题")
    files = prepare(ctx, ident, value, paths, base, topic_dir, source_dir, classification)
    if record:
        history = path.parent / "history"
        store.directory(history)
        store.write(history / (record["plan"] + ".json"), record)
    record = {
        "id": ident,
        "topic": topic,
        "plan": plan,
        "expected": value["expected"],
        "files": files,
        "status": "pending",
    }
    store.directory(path.parent.parent)
    store.directory(path.parent)
    store.write(path, record)
    return apply(ctx, path, record, paths)
