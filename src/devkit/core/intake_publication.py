"""Classify sources and publish explicitly authorized summaries."""

import hashlib

from devkit.core.intake_plan import PUB_KEYS, journal_path, path_digest, prepare, target_paths, validate_document
from devkit.runtime import intake_context, intake_queue, intake_records, intake_store
from devkit.runtime.atomic_files import atomic

CLASS_KEYS = {"status", "topics", "types", "areas", "uses", "unread", "questions"}


def classify(ctx, ident, value, owner):
    if (
        not isinstance(value, dict)
        or set(value) - {"members", "ownership", "sharing"} != CLASS_KEYS
        or value["status"] not in {"pending", "classified"}
        or ("ownership" in value and value["ownership"] not in {"pending", "assigned"})
        or ("sharing" in value and value["sharing"] not in {"private", "awaiting_permission"})
        or any(not isinstance(value[key], list) for key in CLASS_KEYS - {"status"})
        or any(
            not isinstance(entry, str) or not entry.strip()
            for key in ("topics", "types", "areas", "uses")
            for entry in value[key]
        )
    ):
        raise ValueError("分类应包括 status、topics、types、areas、uses、unread、questions")
    with intake_records.lock_context(ctx, owner) as active:
        row = intake_records.source_record(active, ident)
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
        if not set(map(intake_records.canonical, row["analysis"]["unread"])) <= set(
            map(intake_records.canonical, value["unread"])
        ):
            raise ValueError("分类应保留程序已登记的未读边界")
        path = intake_queue.classification_path(active, ident)
        intake_records.directory(path.parent)
        intake_records.write(path, value)
        return {"id": ident, "classification": value}


def describe(ctx, row):
    ident = row["id"]
    heads = intake_records.current_receipts(list(intake_records.receipts(ctx)))
    journals = {p.stem: intake_records.read(p) for p in intake_queue.publication_paths(ctx, ident)}
    target = intake_queue.worktree_target(ctx) if journals else None
    return {
        **row,
        "current": heads[row["origin"]]["id"] == ident,
        "classification": intake_queue.classification(ctx, ident),
        "publications": {
            topic: intake_queue.publication_status(ctx, journal, target) for topic, journal in journals.items()
        },
        "publication_targets": {
            topic: (journal.get("target") or {}).get("root") for topic, journal in journals.items()
        },
        "member_locations": [
            {**member, "ref": intake_records.fingerprint([ident, member["path"]])} for member in row["members"]
        ],
    }


def apply(path, record, paths):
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
    intake_records.write(path, record)
    return publication_result(record)


def publication_result(record):
    return {
        "id": record["id"],
        "topic": record["topic"],
        "status": record["status"],
        "paths": record["paths"],
    }


def digest_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def publish(ctx, ident, value, owner, *, topic=None):
    with intake_records.lock_context(ctx, owner) as active:
        source = intake_records.source_record(active, ident)
        intake_store.verify(active, ident)
        if value is not None:
            validate_document(value, active, source)
            return publish_topic(active, ident, value["topic"], value)
        topics = [topic] if topic else [p.stem for p in intake_queue.publication_paths(active, ident)]
        if not topics:
            raise ValueError("没有待续的发布回执")
        results = [publish_topic(active, ident, entry, None) for entry in topics]
        return results[0] if len(results) == 1 else {"id": ident, "publications": results}


def publish_topic(ctx, ident, topic, value):
    path = journal_path(ctx, ident, topic)
    paths, base, topic_dir, source_dir = target_paths(ctx, ident, topic)
    record = intake_records.read(path) if path.exists() or path.is_symlink() else None
    plan = intake_records.fingerprint(value) if value is not None else None
    if record and (record["id"] != ident or record["topic"] != topic):
        raise ValueError("发布回执与来源号或专题不符")
    target = intake_queue.worktree_target(ctx)
    relative = {key: destination.relative_to(ctx.root).as_posix() for key, destination in paths.items()}
    if record and (record.get("target") != target or record.get("paths") != relative):
        raise ValueError("回执绑定另一实际工作树或旧版未绑定，请在原工作树核对")
    basis = intake_queue.publication_basis(intake_queue.classification(ctx, ident), topic)
    outdated = record is not None and record.get("classification_basis") != basis
    if outdated and value is None:
        raise ValueError("分类或共享许可已变化，请核实当前文件并提供新的发布计划")
    if record and not outdated and (plan is None or record["plan"] == plan):
        if record["status"] == "published":
            if intake_queue.publication_status(ctx, record, target) != "published":
                raise ValueError("发布内容或本次索引行已变化，请核对现场后提供新的发布计划")
            return publication_result(record)
        require_sharing(ctx, ident, topic, record.get("share") is True)
        return apply(path, record, paths)
    if value is None:
        raise ValueError("没有待续的发布回执")
    if record and record["status"] != "published" and not outdated:
        raise ValueError("已有待续的不同计划，请保留计划并核对冲突")
    share = value.get("share") is True
    classification = require_sharing(ctx, ident, topic, share)
    files, rows = prepare(ctx, ident, value, paths, base, topic_dir, source_dir, classification)
    if record:
        history = path.parent / "history"
        intake_records.directory(history)
        intake_records.write(history / (intake_records.fingerprint(record) + ".json"), record)
    record = {
        "id": ident,
        "topic": topic,
        "plan": plan,
        "expected": value["expected"],
        "files": files,
        "status": "pending",
        "share": share,
        "classification_basis": basis,
        "target": target,
        "paths": relative,
        "digests": {key: digest_text(files[key]) for key in ("source", "summary")},
        "rows": rows,
    }
    intake_records.directory(path.parent.parent)
    intake_records.directory(path.parent)
    intake_records.write(path, record)
    return apply(path, record, paths)


def require_sharing(ctx, ident, topic, share):
    value = intake_queue.classification(ctx, ident)
    if not value or topic not in value["topics"]:
        raise ValueError("发布前请先运行 devkit intake classify 并登记专题")
    status, ownership, sharing = intake_queue.classification_policy(value)
    if sharing == "private":
        raise ValueError("来源已登记为仅私存")
    if not share and (status == "pending" or ownership == "pending" or sharing == "awaiting_permission"):
        raise ValueError("待定资料需要在单独发布计划中明确 share=true")
    return value
