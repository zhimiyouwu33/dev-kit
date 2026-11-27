"""Authenticate scoped decisions within an existing, independently approved design review."""

import re
import tomllib

try:
    from .design_inputs import content, git, inventory, path_name, strings
    from .local_specs import HASH, documents
except ImportError:
    from design_inputs import content, git, inventory, path_name, strings
    from local_specs import HASH, documents


def public_review_object(root, revision, approved_at, review, plan, data, objects):
    """Keep the original public review bytes; only scoped decision tables may follow."""
    approved = inventory(root, approved_at)
    for path in [review, *data["evidence_files"]]:
        if path not in approved or approved[path][0] != objects[path][0]:
            raise ValueError(f"独立审核依据或文件模式已变化：{path}")
    if approved[review] == objects[review]:
        return approved[review]
    original = git(root, "show", f"{approved_at}:{review}")
    current = git(root, "show", f"{revision}:{review}")
    if not current.startswith(original) or not current[len(original) :].startswith(b"\n"):
        raise ValueError("批准的独立审核原文已变化；局部定点决定只能追加")
    addition = tomllib.loads(current[len(original) :].decode())
    validate_scoped_rows(addition, plan["local_specs"])
    expected = tomllib.loads(original.decode())
    for key, rows in addition.items():
        expected.setdefault(key, []).extend(rows)
    if not addition or expected != data:
        raise ValueError("定点决定不能改写已批准的公共审核")
    return approved[review]


def valid_oid(value):
    return isinstance(value, str) and re.fullmatch(HASH, value)


def validate_scoped_rows(rows, areas):
    for key, records in rows.items():
        if key not in {"local_spec_review", "implementation_review"} or not isinstance(records, list):
            raise ValueError("定点独审只接受局部规格或实现审核记录")
        for row in records:
            fields = (
                {"node", "source", "folder"}
                if key == "local_spec_review"
                else {"node", "path", "before", "after", "cases"}
            )
            if not isinstance(row, dict) or row.keys() != fields or not isinstance(row["node"], str):
                raise ValueError("定点独审记录字段不完整或含未知字段")
            node = row["node"]
            if node not in areas:
                raise ValueError("定点独审节点不在已批准局部写域内")
            if key == "local_spec_review":
                folder = rf"modules/{re.escape(node)}/changes/(?:archive/)?[a-z0-9-]+"
                if not re.fullmatch(folder, str(row["folder"])) or not valid_oid(row["source"]):
                    raise ValueError("局部规格独审需要本区域增量目录和固定来源提交")
            else:
                if (
                    row["path"] not in areas[node].get("private_sources", [])
                    or not all(valid_oid(row[field]) for field in ("before", "after"))
                    or row["before"] == row["after"]
                ):
                    raise ValueError("实现独审需要已声明的私有路径与准确新旧成果")
                for case in strings(row["cases"], "独审指定的必跑边界用例"):
                    file, _, name = case.partition("::")
                    if file not in areas[node]["checks"] or not re.fullmatch(r"test_[A-Za-z0-9_]+", name):
                        raise ValueError("局部实现独审须引用已固定检查文件中的具名测试")


def reviewed_folder(root, trusted, rows, node, anchor, folder):
    def evidence(revision):
        files = inventory(root, revision)
        return [files.get(f"{folder}/{name}.md") for name in ("proposal", "delta", "tasks")]

    inputs = evidence(anchor)
    matches = []
    for row in rows:
        if (row["node"], row["folder"]) == (node, folder):
            git(root, "merge-base", "--is-ancestor", row["source"], trusted)
            if inputs == evidence(row["source"]):
                matches.append(row["source"])
    if len(matches) != 1:
        raise ValueError(f"自由文字局部规格缺少唯一的公共边界独审：{node} {anchor}:{folder}/delta.md")
    return matches[0]


def authorized_changes(root, revision, approval_revision, plan, review, transition_from=None):
    areas = plan.get("local_specs", {})
    named = set()
    plan["_scoped_evidence"] = {}
    if not areas:
        return named
    before, after = inventory(root, approval_revision), inventory(root, revision)
    base = inventory(root, transition_from) if transition_from else None
    data = tomllib.loads(content(root, revision, review))
    records = {k: data[k] for k in ("local_spec_review", "implementation_review") if k in data}
    validate_scoped_rows(records, areas)
    trusted = git(root, "merge-base", revision, "refs/heads/main").decode().strip()
    if records and inventory(root, trusted).get(review) != after[review]:
        raise ValueError("区域定点独审须来自正式线；施工分支不能自批")
    for node, meta in areas.items():
        _, revisions = documents(root, revision, node)
        outcomes = {}
        for anchor, folder in revisions:
            git(root, "merge-base", "--is-ancestor", anchor, trusted)
            source = reviewed_folder(root, trusted, records.get("local_spec_review", []), node, anchor, folder)
            tasks = content(root, anchor, folder + "/tasks.md")
            for path, blob in re.findall(rf"^- 已核私有成果：([^\s]+) ({HASH})$", tasks, re.M):
                path = path_name(path)
                if path not in meta.get("private_sources", []):
                    raise ValueError(f"增量记录的实现不在本区域已批私有路径：{path}")
                original = inventory(root, source)[path]
                matches = [
                    row
                    for row in records.get("implementation_review", [])
                    if (row["node"], row["path"], row["before"], row["after"]) == (node, path, original[1], blob)
                ]
                if len(matches) != 1:
                    raise ValueError(f"源码可能影响公共行为；需对 {path} 的实际新旧成果定点独审")
                outcomes[path] = (original, (original[0], blob), matches[0]["cases"])
        for path in meta.get("private_sources", []):
            if path in outcomes:
                original, approved, cases = outcomes[path]
                if base is not None and base[path] != after[path] and base[path] != original:
                    raise ValueError(f"候选私有成果的定点独审与实际基点不符：{path}")
                if after[path] != approved:
                    raise ValueError(f"私有成果 {path} 与已确认的准确新版本不一致")
                named.update(cases)
            elif (
                (base is not None and base[path] != after[path])
                or before.get(path) != after.get(path)
                or any(
                    (row["node"], row["path"], row["after"]) == (node, path, after[path][1])
                    for row in records.get("implementation_review", [])
                )
            ):
                raise ValueError(f"私有成果 {path} 未在已确认增量中固定；需区域独审")
        if revisions:
            plan["_scoped_evidence"][node] = {
                "review": after[review][1],
                "implementations": {
                    path: {"before": old[1], "after": new[1], "cases": cases}
                    for path, (old, new, cases) in outcomes.items()
                },
            }
    return named
