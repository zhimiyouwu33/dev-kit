"""Freeze task inputs and track scoped work across Git worktrees."""

from __future__ import annotations

import json
import os
import re
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote_from_bytes

from .common import (
    WorkflowError,
    _invalid_constant,
    _plain_project_path,
    _run_git,
    _text,
    _unique_keys,
    canonical_hash,
    git,
    head_sha,
    kit_identity,
    load_area,
    load_project,
    read_json,
    repo_root,
    require_clean,
    safe_relative,
    sha256_file,
    state_dir,
    utc_now,
    validate_id,
    write_json,
)
from .project import _check_installs, _load_lock


_RESOURCES = Path(__file__).resolve().parent / "resources"
_HOST_PREFIX = {"codex": ".agents", "claude": ".claude"}
_LOCK_PATH = ".workflow/kit.lock.json"
_TERMINAL_STATUSES = {"completed", "abandoned"}


def _local_directory(state, name):
    directory = state / name
    try:
        if directory.is_symlink():
            raise WorkflowError(f"Task state path must not be a symbolic link: {directory}")
        directory.mkdir(exist_ok=True)
    except OSError as error:
        raise WorkflowError(f"Cannot prepare task state directory {directory}: {error}") from error
    return directory


@contextmanager
def _lock_tasks(state):
    """Serialize task mutations and release the lock on process exit."""
    lock_path = state / "tasks.lock"
    try:
        if lock_path.is_symlink():
            raise WorkflowError(f"Task lock must not be a symbolic link: {lock_path}")
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
        with os.fdopen(os.open(lock_path, flags, 0o600), "r+b") as lock:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
            else:
                import fcntl

                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            yield
    except OSError as error:
        raise WorkflowError(f"Cannot update task state at {state}: {error}") from error


def _record_path(directory, task_id):
    return directory / f"{validate_id(task_id)}.json"


def _read_task(path):
    if path.is_symlink() or not path.is_file():
        raise WorkflowError(f"Task record is missing or unsafe: {path}")
    task = read_json(path)
    if not isinstance(task, dict) or task.get("schema_version") != 1 or task.get("id") != path.stem:
        raise WorkflowError(f"Invalid task record: {path}")
    mutable = {"manifest_sha256", "status", "closed_at"}
    manifest = {key: value for key, value in task.items() if key not in mutable}
    if task.get("manifest_sha256") != canonical_hash(manifest):
        raise WorkflowError(f"Task manifest digest changed: {path}")
    if not isinstance(task.get("status"), str) or task["status"] not in {"active", *_TERMINAL_STATUSES}:
        raise WorkflowError(f"Invalid task status: {path}")
    return task


def _paths(root, values, label, *, allow_dot=False):
    if not isinstance(values, list):
        raise WorkflowError(f"{label} must be a list of project-relative paths")
    return list(dict.fromkeys(safe_relative(root, value, allow_dot=allow_dot) for value in values))


def _within(path, prefix):
    return prefix == "." or path == prefix or path.startswith(prefix + "/")


def _check_writers(tasks, area_id, allow):
    for path in sorted(tasks.glob("*.json")):
        existing = _read_task(path)
        if existing["status"] != "active":
            continue
        same_root = area_id == existing["area_id"] == "root"
        overlaps = any(
            _within(first, second) or _within(second, first)
            for first in allow
            for second in existing["write_allow"]
        )
        if same_root or overlaps:
            raise WorkflowError(f"Write scope overlaps active task {existing['id']!r}")


def _target(root, integration_ref, base_ref):
    integration = integration_ref if integration_ref.startswith("refs/") else f"refs/heads/{integration_ref}"
    if base_ref is None:
        return integration, head_sha(root, integration)
    requested = _text(base_ref, "Base reference")
    if not requested.startswith("refs/"):
        branch = f"refs/heads/{requested}"
        if branch in git(root, "for-each-ref", "--format=%(refname)", "refs/heads").splitlines():
            requested = branch
    reference = git(root, "rev-parse", "--verify", "--symbolic-full-name", "--end-of-options", requested)
    if reference.startswith("refs/"):
        return reference, head_sha(root, reference)
    if re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", requested) and requested == head_sha(root, integration):
        return integration, requested
    raise WorkflowError("Base must be a named Git target or the full SHA of the current integration target")


def _base_blob(root, base_sha, relative):
    listing = _run_git(root, "ls-tree", "--full-tree", "-z", base_sha, "--", relative)
    for entry in listing.split("\0"):
        if not entry:
            continue
        metadata, path = entry.split("\t", 1)
        mode, kind, object_id = metadata.split()
        if path == relative and mode in {"100644", "100755"} and kind == "blob":
            return object_id
    raise WorkflowError(f"Base {base_sha} must contain a tracked regular file at {relative}")


def _check_base_bindings(root, base_sha, bindings):
    for relative, current in bindings.items():
        object_id = _base_blob(root, base_sha, relative)
        try:
            original = json.loads(
                _run_git(root, "cat-file", "blob", object_id),
                object_pairs_hook=_unique_keys,
                parse_constant=_invalid_constant,
            )
        except (ValueError, RecursionError) as error:
            raise WorkflowError(f"Invalid binding at base {base_sha}: {relative}") from error
        if canonical_hash(original) != canonical_hash(current):
            raise WorkflowError(f"Stale base {base_sha}: committed binding differs at {relative}")


def _worktrees(root):
    result = _run_git(root, "worktree", "list", "--porcelain", "-z")
    return [Path(line.removeprefix("worktree ")).resolve() for line in result.split("\0") if line.startswith("worktree ")]


def _workspace_path(root, state, task_id, workspace):
    worktrees = _worktrees(root)
    primary = worktrees[0] if worktrees else root
    try:
        path = (
            primary.with_name(f"{primary.name}-work") / task_id
            if workspace is None
            else root / Path(workspace).expanduser()
        )
        if any(part.casefold() == ".git" for part in path.parts) or path.is_symlink():
            raise WorkflowError(f"Unsafe worktree destination: {path}")
        target = path.resolve()
        if target.exists():
            raise WorkflowError(f"Worktree destination already exists: {target}")
        if any(target.is_relative_to(existing) for existing in [root, *worktrees, state.parent]):
            raise WorkflowError(f"Worktree destination is inside an existing worktree or Git directory: {target}")
        parent = target.parent
        while not parent.exists():
            parent = parent.parent
        if not parent.is_dir():
            raise WorkflowError(f"Worktree destination has a parent that is not a directory: {parent}")
        try:
            in_git = git(parent, "rev-parse", "--is-inside-work-tree", "--is-inside-git-dir").splitlines()
        except WorkflowError:
            in_git = []
        if "true" in in_git:
            raise WorkflowError(f"Worktree destination is inside another Git repository: {target}")
        return target
    except (OSError, RuntimeError, TypeError, ValueError) as error:
        raise WorkflowError(f"Cannot resolve worktree destination {workspace!r}: {error}") from error


def _host(host):
    if not isinstance(host, str) or host not in {"generic", *_HOST_PREFIX}:
        raise WorkflowError("Host must be generic, codex, or claude")
    return host


def _routes(kit):
    profiles = read_json(_RESOURCES / "profiles.json")
    skills = profiles["task"]["skills"]
    return [
        {"name": name, "sha256": kit["files"][f"resources/skills/{name}/SKILL.md"]}
        for name in skills
    ]


def _input_sha(worktree, relative):
    path = _plain_project_path(worktree, relative)
    if not path.is_file():
        raise WorkflowError(f"Task input is not a regular file: {relative}")
    return sha256_file(path)


def _check_scope_paths(root, write_allow):
    for relative in write_allow:
        if relative != ".":
            _plain_project_path(root, relative)


def _branch_worktrees(root, reference):
    listing = _run_git(root, "worktree", "list", "--porcelain", "-z")
    paths = []
    for record in listing.split("\0\0"):
        fields = record.split("\0")
        if f"branch {reference}" in fields:
            paths.append(Path(fields[0].removeprefix("worktree ")).resolve())
    return paths


def _undo_new_worktree(root, workspace, reference, base_sha):
    """Undo only the clean worktree we just added and its unchanged branch."""
    if workspace in _branch_worktrees(root, reference):
        if not workspace.is_dir() or git(workspace, "symbolic-ref", "HEAD") != reference:
            raise WorkflowError(f"New worktree changed during task setup: {workspace}")
        if head_sha(workspace) != base_sha:
            raise WorkflowError(f"New worktree HEAD changed during task setup: {workspace}")
        if _run_git(workspace, "ls-files", "--others", "-z", "--"):
            raise WorkflowError(f"New worktree contains untracked files: {workspace}")
        git(root, "worktree", "remove", "--", str(workspace))
    if _branch_worktrees(root, reference):
        raise WorkflowError(f"New branch is still checked out: {reference}")
    git(root, "update-ref", "-d", reference, base_sha)
    if workspace.exists() or workspace.is_symlink():
        raise WorkflowError(f"A directory or file remains at the worktree destination: {workspace}")


def start_task(root, task_id, area_id, title, goal, acceptance, allow=None, inputs=None,
               base_ref=None, workspace=None, host="generic"):
    root = repo_root(root)
    task_id, area_id = validate_id(task_id), validate_id(area_id)
    title, goal, host = _text(title, "Title"), _text(goal, "Goal"), _host(host)
    criteria = [acceptance] if isinstance(acceptance, str) else acceptance
    if not isinstance(criteria, list) or not criteria:
        raise WorkflowError("At least one acceptance criterion is required")
    criteria = [_text(value, "Acceptance criterion") for value in criteria]
    state = state_dir(root)
    with _lock_tasks(state):
        directory = _local_directory(state, "tasks")
        record = _record_path(directory, task_id)
        if record.exists() or record.is_symlink():
            raise WorkflowError(f"Task ID already exists: {task_id}")
        require_clean(root)
        head_sha(root)
        project, area, lock = load_project(root), load_area(root, area_id), _load_lock(root)
        target_ref, base_sha = _target(root, project["integration_ref"], base_ref)
        bindings = {".workflow/project.json": project, f".workflow/areas/{area_id}/AREA.json": area, _LOCK_PATH: lock}
        _check_base_bindings(root, base_sha, bindings)
        area_paths = _paths(root, area["code_paths"], "Area paths", allow_dot=area_id == "root")
        write_allow = _paths(root, area_paths if allow is None else allow, "Write scope", allow_dot=area_id == "root")
        if not write_allow or any(not any(_within(path, prefix) for prefix in area_paths) for path in write_allow):
            raise WorkflowError("Write scope must be a nonempty subset of the area's code paths")
        _check_scope_paths(root, write_allow)
        _check_writers(directory, area_id, write_allow)
        default_inputs = [area["entry"], *area["contracts"], project["blueprint"]]
        input_paths = _paths(root, default_inputs if inputs is None else inputs, "Inputs")
        for relative in input_paths:
            _base_blob(root, base_sha, relative)
        kit = kit_identity()
        skills = _routes(kit)
        target = _workspace_path(root, state, task_id, workspace)
        branch = f"task/{project['id']}/{area_id}/int/{task_id}"
        reference = f"refs/heads/{branch}"
        refs = git(root, "for-each-ref", "--format=%(refname)", "refs/heads").splitlines()
        if any(_within(ref, reference) or _within(reference, ref) for ref in refs):
            raise WorkflowError(f"Task branch already exists or conflicts with an existing branch: {branch}")
        git(root, "update-ref", "-m", f"workflow-kit task {task_id}", reference, base_sha, "0" * len(base_sha))
        try:
            git(root, "worktree", "add", "--", str(target), branch)
            if git(target, "symbolic-ref", "HEAD") != reference or head_sha(target) != base_sha:
                raise WorkflowError(f"New worktree differs from the fixed task baseline: {target}")
            require_clean(target)
            _check_scope_paths(target, write_allow)
            first_check = project["required_checks"][0] if project["required_checks"] else None
            manifest = {
                "schema_version": 1,
                "id": task_id,
                "project_id": project["id"],
                "area_id": area_id,
                "title": title,
                "goal": goal,
                "acceptance": criteria,
                "base_sha": base_sha,
                "target_ref": target_ref,
                "branch": branch,
                "worktree": str(target),
                "write_allow": write_allow,
                "input_refs": [{"path": path, "sha256": _input_sha(target, path)} for path in input_paths],
                "global_rules": project["global_rules"],
                "area_entry": area["entry"],
                "area_contracts": area["contracts"],
                "project_blueprint": project["blueprint"],
                "first_check": {"name": first_check, **project["checks"][first_check]} if first_check else None,
                "project_binding_sha256": canonical_hash(project),
                "area_binding_sha256": canonical_hash(area),
                "project_lock_sha256": canonical_hash(lock),
                "project_lock": lock,
                "kit": kit,
                "selected_host": host,
                "skill_route": skills,
                "created_at": utc_now(),
            }
            task = {**manifest, "manifest_sha256": canonical_hash(manifest), "status": "active"}
            write_json(record, task, exclusive=True)
        except (WorkflowError, KeyboardInterrupt) as error:
            try:
                _undo_new_worktree(root, target, reference, base_sha)
            except WorkflowError as cleanup_error:
                raise WorkflowError(f"{error}. Inspect the new worktree at {target}: {cleanup_error}") from error
            raise
        return task


def get_task(root, task_id):
    state = state_dir(repo_root(root))
    directory = _local_directory(state, "tasks")
    return _read_task(_record_path(directory, task_id))


def _task_worktree(root, task):
    worktree = Path(task["worktree"])
    if not worktree.is_absolute() or not worktree.is_dir() or worktree.resolve() != worktree:
        raise WorkflowError(f"Task worktree is missing or moved: {worktree}")
    if repo_root(worktree) != worktree or state_dir(worktree) != state_dir(root):
        raise WorkflowError(f"Task worktree no longer belongs to this repository: {worktree}")
    branch = git(worktree, "symbolic-ref", "--quiet", "HEAD")
    if branch != f"refs/heads/{task['branch']}":
        raise WorkflowError(f"Task worktree is on a different branch: {branch}")
    return worktree


def _git_paths(root, *args):
    return {path for path in _run_git(root, *args).split("\0") if path}


def _changes(worktree, base_sha, head):
    options = ("--name-only", "-z", "--no-renames", "--ignore-submodules=none")
    return {
        "committed": _git_paths(worktree, "diff", *options, base_sha, head, "--"),
        "staged": _git_paths(worktree, "diff", *options, "--cached", head, "--"),
        "unstaged": _git_paths(worktree, "diff", *options, "--"),
        "untracked": _git_paths(worktree, "ls-files", "--others", "--exclude-standard", "-z", "--"),
    }


def check_scope(root, task_id):
    root = repo_root(root)
    task = get_task(root, task_id)
    worktree = _task_worktree(root, task)
    head = head_sha(worktree)
    changes = _changes(worktree, task["base_sha"], head)
    changed = sorted(set().union(*changes.values()))
    violations = []
    for path in changed:
        try:
            safe_relative(worktree, path)
            resolved = (worktree / path).resolve().relative_to(worktree).as_posix()
        except (WorkflowError, OSError, RuntimeError, ValueError):
            violations.append(path)
            continue
        if not any(_within(path, prefix) for prefix in task["write_allow"]) or not any(
            _within(resolved, prefix) for prefix in task["write_allow"]
        ):
            violations.append(path)
    return {
        "ok": not violations,
        "task_id": task_id,
        "base_sha": task["base_sha"],
        "head_sha": head,
        "changed": changed,
        "violations": violations,
        "layers": {layer: sorted(paths) for layer, paths in changes.items()},
    }


def checkpoint(root, task_id, done, next_step, risks=""):
    root = repo_root(root)
    done = _text(done, "Checkpoint progress")
    next_step = _text(next_step, "Checkpoint next step")
    if not isinstance(risks, str) or "\0" in risks:
        raise WorkflowError("Checkpoint risks must be text")
    state = state_dir(root)
    with _lock_tasks(state):
        task = get_task(root, task_id)
        if task["status"] != "active":
            raise WorkflowError(f"Task is already closed: {task_id}")
        worktree = _task_worktree(root, task)
        head = head_sha(worktree)
        changes = _changes(worktree, task["base_sha"], head)
        dirty_paths = sorted(changes["staged"] | changes["unstaged"] | changes["untracked"])
        result = {
            "schema_version": 1,
            "task_id": task_id,
            "head_sha": head,
            "dirty_paths": dirty_paths,
            "done": done,
            "next_step": next_step,
            "risks": risks,
            "created_at": utc_now(),
        }
        write_json(_record_path(_local_directory(state, "checkpoints"), task_id), result)
        return result


def close_task(root, task_id, status="completed"):
    if not isinstance(status, str) or status not in _TERMINAL_STATUSES:
        raise WorkflowError("Closing status must be completed or abandoned")
    state = state_dir(repo_root(root))
    with _lock_tasks(state):
        record = _record_path(_local_directory(state, "tasks"), task_id)
        task = _read_task(record)
        if task["status"] == status:
            return task
        if task["status"] != "active":
            raise WorkflowError(f"Task is already closed as {task['status']}: {task_id}")
        task.update(status=status, closed_at=utc_now())
        write_json(record, task)
        return task


def _checkpoint_record(state, task_id):
    path = _record_path(state / "checkpoints", task_id)
    if path.parent.is_symlink() or path.is_symlink():
        raise WorkflowError(f"Checkpoint path must not use a symbolic link: {path}")
    if not path.exists():
        return None
    result = read_json(path)
    if not isinstance(result, dict) or result.get("task_id") != task_id or result.get("schema_version") != 1:
        raise WorkflowError(f"Invalid checkpoint record: {path}")
    return result


def _binding_warnings(root, task, label, warnings):
    bindings = (
        (load_project, "project_binding_sha256", "项目绑定"),
        (lambda current: load_area(current, task["area_id"]), "area_binding_sha256", "区域绑定"),
        (_load_lock, "project_lock_sha256", "项目 kit 锁"),
    )
    for load, key, binding in bindings:
        try:
            if canonical_hash(load(root)) != task[key]:
                warnings.append(f"{label}的{binding}与任务固定记录不同。")
        except WorkflowError as error:
            warnings.append(f"无法核对{label}的{binding}。{error}")


def _skill_route(task, host, workspace, warnings):
    installation = task["project_lock"]["hosts"].get(host)
    files = {}
    if host != "generic":
        if isinstance(installation, dict) and isinstance(installation.get("files"), dict):
            files = installation["files"]
            if workspace is not None:
                _check_installs(workspace, {"hosts": {host: installation}}, warnings)
        else:
            warnings.append(f"任务固定的项目锁未记录 {host} 技能安装。以下链接使用 kit 内资源。")
    route = []
    for skill in task["skill_route"]:
        name = skill["name"]
        relative = f"{_HOST_PREFIX.get(host, '')}/skills/{name}/SKILL.md"
        if workspace is not None and relative in files:
            route.append({"name": name, "path": str(workspace / relative), "sha256": files[relative]})
        else:
            route.append({"name": name, "path": str(_RESOURCES / "skills" / name / "SKILL.md"), "sha256": skill["sha256"]})
    return route


def _link(label, path):
    label = label.replace("\\", "\\\\").replace("]", "\\]").replace("\n", "\\n")
    destination = quote_from_bytes(os.fsencode(path), safe="/:")
    return f"[{label}]({destination})"


def task_context(root, task_id, host=None):
    root = repo_root(root)
    task = get_task(root, task_id)
    display_host = _host(host) if host is not None else task["selected_host"]
    warnings = []
    saved = _checkpoint_record(state_dir(root), task_id)
    try:
        worktree = _task_worktree(root, task)
        current_head = head_sha(worktree)
    except WorkflowError as error:
        worktree, current_head = None, None
        warnings.append(str(error))
    if display_host != task["selected_host"]:
        warnings.append(f"此视图采用 {display_host} 技能路径。任务创建时选择的是 {task['selected_host']}。")
    actual_kit = kit_identity()
    if actual_kit != task["kit"]:
        warnings.append("当前运行的 kit 与任务固定的 kit 内容摘要不同。")
    if task["project_lock"]["kit"] != task["kit"]:
        warnings.append("任务启动时的 kit 与当时项目 kit 锁记录不同。")
    _binding_warnings(root, task, "调用仓库", warnings)
    if worktree is not None:
        if worktree != root:
            _binding_warnings(worktree, task, "任务工作区", warnings)
        for entry in task["input_refs"]:
            path = entry["path"]
            try:
                if _input_sha(worktree, path) != entry["sha256"]:
                    warnings.append(f"工作区输入有改动，固定摘要仍对应任务基线检出内容。文件 `{path}`。")
            except WorkflowError as error:
                warnings.append(f"无法核对工作区输入 `{path}`。{error}")
    if saved and current_head and saved["head_sha"] != current_head:
        warnings.append("当前 HEAD 与最近检查点记录的 HEAD 不同。")
    route = _skill_route(task, display_host, worktree, warnings)
    recorded_workspace = Path(task["worktree"])
    lines = [
        f"# {task['title']}",
        "",
        f"任务 `{task_id}` · 项目 `{task['project_id']}` · 区域 `{task['area_id']}` · `{task['status']}`",
        "",
        task["goal"],
        "",
        f"- 工作区 `{recorded_workspace}`",
        f"- 任务分支 `{task['branch']}`",
        f"- 基线 `{task['base_sha']}` · 目标 `{task['target_ref']}`",
        f"- 写入范围 {', '.join(f'`{path}`' for path in task['write_allow'])}",
        "- 范围检查用于复核工作区。访问权限由宿主执行环境管理。",
        "",
        "## 验收条件",
        "",
    ]
    lines.extend(f"- {criterion}" for criterion in task["acceptance"])
    if task["first_check"]:
        check = task["first_check"]
        lines.extend(["", f"首项必需检查 `{check['name']}` 的参数数组 `{json.dumps(check['argv'], ensure_ascii=False)}`。"])
    if task["global_rules"]:
        lines.extend(["", "## 项目约束", ""])
        lines.extend(f"- {rule}" for rule in task["global_rules"])
    lines.extend(["", "## 续接", ""])
    if current_head:
        lines.append(f"- 当前 HEAD `{current_head}`")
    if saved:
        lines.extend([
            f"- 检查点 `{saved['created_at']}` · HEAD `{saved['head_sha']}`",
            f"- 已完成 {saved['done']}",
            f"- 下一步 {saved['next_step']}",
        ])
        if saved["dirty_paths"]:
            lines.append(f"- 当时未提交路径 {', '.join(f'`{path}`' for path in saved['dirty_paths'])}")
        if saved["risks"]:
            lines.append(f"- 风险 {saved['risks']}")
    else:
        lines.append("- 尚无检查点。先确认验收条件和区域入口，再开始工作。")
    lines.extend(["", "## 固定输入", ""])
    for entry in task["input_refs"]:
        lines.append(f"- {_link(entry['path'], recorded_workspace / entry['path'])} · SHA256 `{entry['sha256']}`")
    if not task["input_refs"]:
        lines.append("- 本任务没有固定输入文件。")
    lines.extend(["", f"## 技能入口 · {display_host}", ""])
    for skill in route:
        lines.append(f"- {_link(skill['name'], skill['path'])} · SHA256 `{skill['sha256']}`")
    lines.extend([
        "",
        f"Kit `{task['kit']['version']}` · `{task['kit']['sha256']}`",
        f"项目 kit 锁 `{task['project_lock_sha256']}`",
    ])
    if warnings:
        lines.extend(["", "## 当前状态提醒", ""])
        lines.extend(f"- {warning}" for warning in warnings)
    return {
        "text": "\n".join(lines) + "\n",
        "task": task,
        "checkpoint": saved,
        "current_head_sha": current_head,
        "skill_route": route,
        "warnings": warnings,
    }
