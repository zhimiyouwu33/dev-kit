"""Project initialization, area bindings, validation, and skill installation."""

from __future__ import annotations

import hashlib
import os
import re
from contextlib import contextmanager
from graphlib import CycleError, TopologicalSorter
from pathlib import Path, PurePosixPath

from .common import (
    WorkflowError,
    _atomic_write,
    _binding,
    _check_definition,
    _json_bytes,
    _list,
    _plain_project_path,
    _state_path,
    _text,
    canonical_hash,
    git,
    head_sha,
    kit_identity,
    load_area,
    load_project,
    read_json,
    repo_root,
    safe_relative,
    sha256_file,
    state_dir,
    validate_id,
    write_json,
)


_PROJECT_PATH = ".workflow/project.json"
_LOCK_PATH = ".workflow/kit.lock.json"
_BLUEPRINT_PATH = ".workflow/docs/blueprint.md"
_HOST_PATHS = {"codex": ".agents/skills", "claude": ".claude/skills"}
_SKILLS = Path(__file__).resolve().parent / "resources" / "skills"


def _at_repo_root(root):
    root = Path(root).resolve()
    actual_root = repo_root(root)
    if actual_root != root:
        raise WorkflowError(f"Use the Git worktree root: {actual_root}")
    return root


@contextmanager
def _project_update(root):
    lock = state_dir(root) / "project.lock"
    try:
        descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as error:
        raise WorkflowError(f"A project update already holds {lock}") from error
    except OSError as error:
        raise WorkflowError(f"Cannot lock project {root}: {error}") from error
    try:
        os.close(descriptor)
        yield
    finally:
        lock.unlink()


def _present(path):
    return path.is_symlink() or path.exists()


@contextmanager
def _create_files(files):
    created = []
    directories = []
    try:
        for path, payload in files.items():
            missing = []
            parent = path.parent
            while not parent.exists():
                missing.append(parent)
                parent = parent.parent
            for directory in reversed(missing):
                directory.mkdir()
                directories.append(directory)
            _atomic_write(path, payload, exclusive=True)
            created.append((path, path.stat()))
        yield
    except BaseException as error:
        for path, original in reversed(created):
            try:
                current = path.lstat()
                if os.path.samestat(current, original) and current.st_mtime_ns == original.st_mtime_ns:
                    path.unlink()
            except OSError:
                pass
        for directory in reversed(directories):
            try:
                directory.rmdir()
            except OSError:
                pass
        if isinstance(error, OSError):
            raise WorkflowError(f"Cannot create workflow files: {error}") from error
        raise


def _area_record(area_id, name, paths, depends_on, contracts, owner, container_id, derived_from):
    return {
        "schema_version": 1,
        "id": area_id,
        "name": name,
        "container_id": container_id,
        "owner": owner,
        "code_paths": paths,
        "depends_on": depends_on,
        "contracts": contracts,
        "entry": f".workflow/areas/{area_id}/INDEX.md",
        "derived_from": derived_from,
        "capabilities": [],
    }


def _area_index(area):
    title = " ".join(area["name"].split())
    return (
        f"# {title}\n\n"
        "区域绑定见 [AREA.json](AREA.json)，项目工作方式见 [工作流索引](../../INDEX.md)。\n"
        "在此记录本区需要按任务查阅的需求、设计和合同入口。\n"
    )


def _check_branch(branch):
    branch = _text(branch, "Integration reference")
    name = branch.removeprefix("refs/heads/")
    if (
        branch.startswith("refs/") and not branch.startswith("refs/heads/")
        or name.startswith(("-", "/"))
        or name == "HEAD"
    ):
        raise WorkflowError(f"Expected a Git branch name: {branch!r}")
    return name


def init_project(root, project_id, name, integration_ref="main"):
    project_id = validate_id(project_id)
    name = _text(name, "Project name")
    branch = _check_branch(integration_ref)
    root = Path(root).resolve()
    try:
        if _present(root / ".workflow"):
            raise WorkflowError(f"Workflow directory already exists: {root / '.workflow'}")
        root.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise WorkflowError(f"Cannot prepare project directory {root}: {error}") from error
    git(root, "check-ref-format", f"refs/heads/{branch}")
    try:
        existing_root = repo_root(root)
    except WorkflowError:
        if _present(root / ".git"):
            raise
        try:
            bare = git(root, "rev-parse", "--is-bare-repository") == "true"
        except WorkflowError:
            bare = False
        if bare:
            raise WorkflowError(f"Project needs a Git worktree: {root}")
        git(root, "init", "--initial-branch", branch)
        existing_root = repo_root(root)
    if existing_root != root:
        raise WorkflowError(f"Project must use the Git worktree root: {existing_root}")

    project = {
        "schema_version": 1,
        "id": project_id,
        "name": name,
        "integration_ref": integration_ref,
        "blueprint": _BLUEPRINT_PATH,
        "global_rules": [
            "遵守项目已有约定，只在任务明确的范围内修改。",
            "在登记交付前运行绑定的检查并保留实际结果。",
        ],
        "checks": {},
        "required_checks": [],
    }
    area = _area_record("root", name, ["."], [], [], "root-owner", None, [])
    identity = {"schema_version": 1, "kit": kit_identity(), "hosts": {}}
    title = " ".join(name.split())
    files = {
        root / _PROJECT_PATH: _json_bytes(project, pretty=True),
        root / _LOCK_PATH: _json_bytes(identity, pretty=True),
        root / ".workflow/areas/root/AREA.json": _json_bytes(area, pretty=True),
        root / area["entry"]: _area_index(area).encode("utf-8"),
        root / _BLUEPRINT_PATH: (
            f"# {title} 项目蓝图\n\n"
            "在此记录当前项目目标、整体边界、跨区域约束与需要人工确认的决策。\n"
            "项目及区域绑定入口见 [工作流索引](../INDEX.md)。\n"
        ).encode("utf-8"),
        root / ".workflow/INDEX.md": (
            f"# {title} 工作流\n\n"
            "- [项目蓝图](docs/blueprint.md)\n"
            "- [项目绑定与检查命令](project.json)\n"
            "- [默认根区域](areas/root/INDEX.md)\n"
            "- [套件版本锁](kit.lock.json)\n"
        ).encode("utf-8"),
    }
    with _project_update(root):
        if _present(root / ".workflow"):
            raise WorkflowError(f"Workflow directory already exists: {root / '.workflow'}")
        if not _present(root / "AGENTS.md"):
            files[root / "AGENTS.md"] = (
                "# 项目工作流\n\n"
                "开始工作前查看 [.workflow/INDEX.md](.workflow/INDEX.md)，按任务记录核对修改范围和验收检查。\n"
                "保留真实检查结果，并维护本次任务涉及的项目原件。\n"
            ).encode("utf-8")
        with _create_files(files):
            pass
    return {"root": str(root), "project": project, "created": [path.relative_to(root).as_posix() for path in files]}


def _read_areas(root, errors):
    try:
        directory = _plain_project_path(root, ".workflow/areas")
        entries = sorted(directory.iterdir())
    except (OSError, WorkflowError) as error:
        errors.append(f"Cannot list area bindings: {error}")
        return {}
    areas = {}
    for entry in entries:
        if entry.is_dir() or entry.is_symlink():
            try:
                areas[entry.name] = load_area(root, entry.name)
            except WorkflowError as error:
                errors.append(str(error))
    if "root" not in areas:
        errors.append("The root area is missing or invalid")
    return areas


def _related_paths(left, right):
    return left.is_relative_to(right) or right.is_relative_to(left)


def _area_errors(root, areas):
    errors = []
    paths = []
    for area_id, area in areas.items():
        if len(set(area["depends_on"])) != len(area["depends_on"]):
            errors.append(f"Area {area_id!r} has duplicate dependencies")
        for dependency in area["depends_on"]:
            if dependency not in areas:
                errors.append(f"Area {area_id!r} depends on missing area {dependency!r}")
        container = area["container_id"]
        if container is not None and container not in areas:
            errors.append(f"Area {area_id!r} has missing container {container!r}")
        if area_id == "root":
            continue
        for path in area["code_paths"]:
            lexical = PurePosixPath(path)
            resolved = PurePosixPath((root / path).resolve().relative_to(root).as_posix())
            for previous_id, previous_lexical, previous_resolved in paths:
                if _related_paths(lexical, previous_lexical) or _related_paths(resolved, previous_resolved):
                    errors.append(f"Area paths overlap: {previous_id}:{previous_lexical} and {area_id}:{lexical}")
            paths.append((area_id, lexical, resolved))
    dependencies = {area_id: area["depends_on"] for area_id, area in areas.items()}
    containers = {
        area_id: [area["container_id"]] if area["container_id"] is not None else []
        for area_id, area in areas.items()
    }
    for relation, graph in (("dependency", dependencies), ("container", containers)):
        try:
            TopologicalSorter(graph).prepare()
        except CycleError as error:
            errors.append(f"Area {relation} cycle: {' -> '.join(error.args[1])}")
    return errors


def add_area(root, area_id, name, paths, depends_on=None, contracts=None, owner="area-owner", container_id="root", derived_from=None):
    root = _at_repo_root(root)
    validate_id(area_id)
    if area_id == "root":
        raise WorkflowError("The root area already belongs to the project")
    name = _text(name, "Area name")
    owner = _text(owner, "Area owner")
    validate_id(container_id)
    paths = [safe_relative(root, path) for path in _list(paths, "code_paths")]
    if not paths:
        raise WorkflowError(f"Area {area_id!r} requires at least one code path")
    depends_on = [] if depends_on is None else _list(depends_on, "depends_on")
    for dependency in depends_on:
        validate_id(dependency)
    contracts = [] if contracts is None else _list(contracts, "contracts")
    contracts = [safe_relative(root, path) for path in contracts]
    derived_from = [] if derived_from is None else _list(derived_from, "derived_from")
    area = _area_record(area_id, name, paths, depends_on, contracts, owner, container_id, derived_from)
    area_path = f".workflow/areas/{area_id}/AREA.json"
    with _project_update(root):
        load_project(root)
        binding = _plain_project_path(root, area_path)
        if _present(binding.parent):
            raise WorkflowError(f"Area directory already exists: {binding.parent}")
        errors = []
        areas = _read_areas(root, errors)
        areas[area_id] = area
        errors.extend(_area_errors(root, areas))
        if errors:
            raise WorkflowError("; ".join(errors))
        files = {
            binding: _json_bytes(area, pretty=True),
            _plain_project_path(root, area["entry"]): _area_index(area).encode("utf-8"),
        }
        with _create_files(files):
            pass
    return area


def bind_check(root, name, argv, required=True, timeout_seconds=120):
    root = _at_repo_root(root)
    check = _check_definition(name, argv, timeout_seconds)
    if type(required) is not bool:
        raise WorkflowError("required must be a boolean")
    with _project_update(root):
        project = load_project(root)
        project["checks"][name] = check
        requirements = project["required_checks"]
        if required and name not in requirements:
            requirements.append(name)
        if not required and name in requirements:
            requirements.remove(name)
        write_json(_plain_project_path(root, _PROJECT_PATH), project)
    return {"name": name, **check, "required": required}


def _load_lock(root):
    lock = _binding(root, _LOCK_PATH)
    if not isinstance(lock.get("kit"), dict) or not isinstance(lock.get("hosts"), dict):
        raise WorkflowError("Invalid kit lock; expected kit and hosts objects")
    kit = lock["kit"]
    if (
        not isinstance(kit.get("files"), dict)
        or not isinstance(kit.get("version"), str)
        or any(
            not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None
            for digest in kit["files"].values()
        )
        or kit.get("sha256") != canonical_hash(kit["files"])
    ):
        raise WorkflowError("Invalid kit identity in kit lock")
    return lock


def _check_documents(root, project, areas, errors, warnings):
    if project and not (root / project["blueprint"]).is_file():
        errors.append(f"Project blueprint is missing: {project['blueprint']}")
    for area_id, area in areas.items():
        if not (root / area["entry"]).is_file():
            errors.append(f"Area {area_id!r} entry is missing: {area['entry']}")
        for contract in area["contracts"]:
            if not (root / contract).is_file():
                errors.append(f"Area {area_id!r} contract is missing: {contract}")
        for path in area["code_paths"]:
            if not (root / path).exists():
                warnings.append(f"Area {area_id!r} code path does not exist yet: {path}")


def _check_installs(root, lock, errors):
    for host, install in lock["hosts"].items():
        if host not in _HOST_PATHS or not isinstance(install, dict) or not isinstance(install.get("files"), dict):
            errors.append(f"Invalid host installation record: {host!r}")
            continue
        host_path = PurePosixPath(_HOST_PATHS[host])
        for path, digest in install["files"].items():
            try:
                source = _plain_project_path(root, path)
                if not PurePosixPath(path).is_relative_to(host_path) or sha256_file(source) != digest:
                    errors.append(f"Installed skill differs from its lock: {path}")
            except WorkflowError as error:
                errors.append(str(error))


def doctor(root):
    errors = []
    warnings = []
    report = {"ok": False, "errors": errors, "warnings": warnings, "areas": [], "integration_sha": None}
    try:
        root = _at_repo_root(root)
    except WorkflowError as error:
        errors.append(str(error))
        return report
    project = None
    lock = None
    for loader, record in ((load_project, "project"), (_load_lock, "lock")):
        try:
            data = loader(root)
            if record == "project":
                project = data
            else:
                lock = data
        except WorkflowError as error:
            errors.append(str(error))
    areas = _read_areas(root, errors)
    report["areas"] = sorted(areas)
    errors.extend(_area_errors(root, areas))
    _check_documents(root, project, areas, errors, warnings)
    if lock is not None:
        actual = kit_identity()
        if lock["kit"] != actual:
            warnings.append("The current kit differs from the project kit lock")
        _check_installs(root, lock, errors)
    if project is not None:
        try:
            report["integration_sha"] = head_sha(root, project["integration_ref"])
        except WorkflowError:
            warnings.append(f"Integration reference has no commit yet: {project['integration_ref']}")
        if not project["required_checks"]:
            warnings.append("No required checks are bound")
    report["ok"] = not errors
    return report


def _status_record(path):
    if path.is_symlink() or not path.is_file():
        raise WorkflowError(f"Unsafe local status record: {path}")
    data = read_json(path)
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise WorkflowError(f"Invalid local status record: {path}")
    return data


def _local_tasks(root, warnings):
    try:
        state = _state_path(root)
        directory = state / "tasks"
        if directory.is_symlink():
            raise WorkflowError(f"Local tasks directory must not be a symbolic link: {directory}")
        records = sorted(path for path in directory.iterdir() if path.suffix == ".json")
    except FileNotFoundError:
        return []
    except (OSError, WorkflowError) as error:
        warnings.append(f"Cannot list local tasks: {error}")
        return []

    tasks = []
    checkpoints = state / "checkpoints"
    linked_checkpoints = checkpoints.is_symlink()
    if linked_checkpoints:
        warnings.append(f"Local checkpoints directory must not be a symbolic link: {checkpoints}")
    for path in records:
        try:
            record = _status_record(path)
            if record.get("id") != path.stem:
                raise WorkflowError("Task ID does not match its filename")
            state_value = _text(record.get("status"), "Task status")
            if state_value not in {"active", "completed", "abandoned"}:
                raise WorkflowError(f"Unknown task status: {state_value!r}")
            summary = {
                "id": validate_id(record["id"]),
                "area_id": validate_id(record.get("area_id")),
                "title": _text(record.get("title"), "Task title"),
                "status": state_value,
                "worktree": _text(record.get("worktree"), "Task worktree"),
                "base_sha": _text(record.get("base_sha"), "Task base SHA"),
            }
        except WorkflowError as error:
            warnings.append(f"Cannot read local task {path.name}: {error}")
            continue
        checkpoint = checkpoints / path.name
        if not linked_checkpoints and _present(checkpoint):
            try:
                progress = _status_record(checkpoint)
                if progress.get("task_id") != summary["id"]:
                    raise WorkflowError("Checkpoint task ID does not match its filename")
                summary["next_step"] = _text(progress.get("next_step"), "Checkpoint next step")
            except WorkflowError as error:
                warnings.append(f"Cannot read local checkpoint {path.name}: {error}")
        tasks.append(summary)
    return tasks


def status(root):
    root = _at_repo_root(root)
    project = load_project(root)
    report = doctor(root)
    current = None
    try:
        current = head_sha(root)
    except WorkflowError:
        pass
    return {
        "root": str(root),
        "project": project,
        "areas": [load_area(root, area_id) for area_id in report["areas"]],
        "tasks": _local_tasks(root, report["warnings"]),
        "head_sha": current,
        "integration_sha": report["integration_sha"],
        "ok": report["ok"],
        "errors": report["errors"],
        "warnings": report["warnings"],
    }


def _skill_payloads(root, host, kit_files):
    payloads = {}
    for directory in sorted(_SKILLS.glob("*/")):
        if directory.is_symlink() or not (directory / "SKILL.md").is_file():
            raise WorkflowError(f"Invalid bundled skill directory: {directory.name}")
        name = validate_id(directory.name)
        destination_name = name if name.startswith("workflow-") else f"workflow-{name}"
        for source in sorted(directory.rglob("*")):
            if source.is_symlink():
                raise WorkflowError(f"Bundled skill resource must not be a symbolic link: {source}")
            if source.suffix not in {".md", ".json"} or not source.is_file():
                continue
            relative = source.relative_to(directory).as_posix()
            target = _plain_project_path(root, f"{_HOST_PATHS[host]}/{destination_name}/{relative}")
            if target in payloads:
                raise WorkflowError(f"Two bundled skill resources map to the same path: {target}")
            try:
                payload = source.read_bytes()
            except OSError as error:
                raise WorkflowError(f"Cannot read bundled skill resource {source}: {error}") from error
            source_path = f"resources/skills/{name}/{relative}"
            if hashlib.sha256(payload).hexdigest() != kit_files.get(source_path):
                raise WorkflowError(f"Bundled skill resource differs from kit lock: {source_path}")
            payloads[target] = payload
    if not payloads:
        raise WorkflowError("No bundled skills are available")
    return payloads


def install_skills(root, host):
    if not isinstance(host, str) or host not in _HOST_PATHS:
        raise WorkflowError(f"Unsupported skill host: {host!r}; use codex or claude")
    root = _at_repo_root(root)
    with _project_update(root):
        load_project(root)
        lock = _load_lock(root)
        if lock["kit"] != kit_identity():
            raise WorkflowError("The current kit differs from the project kit lock")
        payloads = _skill_payloads(root, host, lock["kit"]["files"])
        files = {}
        new = {}
        for path, payload in payloads.items():
            relative = path.relative_to(root).as_posix()
            digest = hashlib.sha256(payload).hexdigest()
            files[relative] = digest
            if _present(path):
                if not path.is_file() or sha256_file(path) != digest:
                    raise WorkflowError(f"Existing skill file differs from the bundled resource: {relative}")
            else:
                new[path] = payload
        installation = {"files": files}
        with _create_files(new):
            if lock["hosts"].get(host) != installation:
                lock["hosts"][host] = installation
                write_json(_plain_project_path(root, _LOCK_PATH), lock)
    return {"host": host, "files": files, "created": [path.relative_to(root).as_posix() for path in new]}
