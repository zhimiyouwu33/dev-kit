"""Shared project files, paths, Git commands, and kit identity."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath

from . import __version__


class WorkflowError(Exception):
    """An operation could not safely proceed."""


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _unique_keys(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError(f"duplicate key {key!r}")
        value[key] = item
    return value


def _invalid_constant(value):
    raise ValueError(f"invalid JSON constant {value}")


def read_json(path):
    try:
        with Path(path).open(encoding="utf-8") as stream:
            return json.load(stream, object_pairs_hook=_unique_keys, parse_constant=_invalid_constant)
    except (OSError, ValueError, RecursionError) as error:
        raise WorkflowError(f"Cannot read JSON {path}: {error}") from error


def _atomic_write(path, payload, exclusive=False):
    path = Path(path)
    temporary = None
    try:
        if path.is_symlink():
            raise WorkflowError(f"Refusing to write through symbolic link: {path}")
        mode = None
        if not exclusive and path.exists():
            original = path.stat()
            if not stat.S_ISREG(original.st_mode):
                raise WorkflowError(f"Refusing to replace a non-file: {path}")
            mode = stat.S_IMODE(original.st_mode)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if mode is not None:
            temporary.chmod(mode)
        if exclusive:
            os.link(temporary, path)
        else:
            os.replace(temporary, path)
    except FileExistsError as error:
        raise WorkflowError(f"File already exists: {path}") from error
    except OSError as error:
        raise WorkflowError(f"Cannot write {path}: {error}") from error
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _json_bytes(data, *, pretty=False):
    options = {"indent": 2} if pretty else {"separators": (",", ":")}
    try:
        serialized = json.dumps(data, allow_nan=False, sort_keys=True, ensure_ascii=False, **options)
    except (TypeError, ValueError, RecursionError) as error:
        raise WorkflowError(f"Cannot encode JSON: {error}") from error
    return (serialized + ("\n" if pretty else "")).encode("utf-8", errors="backslashreplace")


def write_json(path, data, exclusive=False):
    _atomic_write(path, _json_bytes(data, pretty=True), exclusive=exclusive)


def sha256_file(path):
    try:
        with Path(path).open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError as error:
        raise WorkflowError(f"Cannot hash {path}: {error}") from error


def canonical_hash(data):
    return hashlib.sha256(_json_bytes(data)).hexdigest()


def validate_id(value):
    if not isinstance(value, str) or re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", value) is None:
        raise WorkflowError(f"Invalid ID {value!r}; use 1–64 lowercase letters, digits, or hyphens")
    return value


def safe_relative(root, value, allow_dot=False):
    """Normalize a relative path and ensure each resolved prefix remains in the project."""
    if isinstance(value, PurePosixPath):
        value = value.as_posix()
    if not isinstance(value, str) or not value or "\x00" in value or "\\" in value:
        raise WorkflowError(f"Invalid relative path: {value!r}")
    path = PurePosixPath(value)
    if path.is_absolute() or PureWindowsPath(value).drive or ".." in path.parts:
        raise WorkflowError(f"Path must stay within the project: {value!r}")
    if not path.parts and not allow_dot:
        raise WorkflowError(f"The project root is not valid here: {value!r}")
    if any(part.casefold() == ".git" for part in path.parts):
        raise WorkflowError(f"Git metadata path is reserved: {value!r}")
    try:
        root = Path(root).resolve()
        prefix = root
        for part in path.parts:
            prefix = prefix / part
            resolved = prefix.resolve()
            if not resolved.is_relative_to(root):
                raise WorkflowError(f"Symbolic link leaves the project: {value!r}")
            if any(part.casefold() == ".git" for part in resolved.relative_to(root).parts):
                raise WorkflowError(f"Symbolic link reaches Git metadata: {value!r}")
    except (OSError, RuntimeError) as error:
        raise WorkflowError(f"Cannot resolve path {value!r}: {error}") from error
    return path.as_posix()


_GIT_PATH_VARIABLES = {
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_DIR",
    "GIT_INDEX_FILE",
    "GIT_NAMESPACE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_WORK_TREE",
}


def _run_git(root, *args):
    environment = {key: value for key, value in os.environ.items() if key not in _GIT_PATH_VARIABLES}
    environment["GIT_TERMINAL_PROMPT"] = "0"
    try:
        result = subprocess.run(
            ["git", "-C", os.fspath(root), *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env=environment,
            check=False,
        )
    except (OSError, ValueError) as error:
        raise WorkflowError(f"Cannot run Git: {error}") from error
    if result.returncode:
        details = (
            result.stderr.decode("utf-8", errors="surrogateescape").strip()
            or result.stdout.decode("utf-8", errors="surrogateescape").strip()
            or f"exit code {result.returncode}"
        )
        raise WorkflowError(f"Git {args[0]} failed: {details}")
    return result.stdout.decode("utf-8", errors="surrogateescape")


def git(root, *args):
    return _run_git(root, *args).strip()


def repo_root(path):
    return Path(_run_git(path, "rev-parse", "--show-toplevel").removesuffix("\n")).resolve()


def head_sha(root, ref="HEAD"):
    if not isinstance(ref, str) or not ref.strip() or "\x00" in ref:
        raise WorkflowError(f"Invalid Git reference: {ref!r}")
    return git(root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}")


def require_clean(root):
    """Require a clean index and worktree, including untracked, unignored files."""
    indexed = _run_git(root, "ls-files", "-v", "-z")
    for entry in indexed.split("\x00"):
        if entry and (entry[0] == "S" or entry[0].islower()):
            raise WorkflowError(
                f"Cannot verify Git worktree cleanliness with skip-worktree or assume-unchanged: {entry[2:]!r}"
            )
    entries = git(root, "status", "--porcelain=v1", "--untracked-files=all", "--ignore-submodules=none")
    if entries:
        raise WorkflowError(f"Git worktree and index must be clean: {root}")


def _state_path(root):
    reported = _run_git(root, "rev-parse", "--git-common-dir").removesuffix("\n")
    path = (Path(root) / reported).resolve() / "workflowkit"
    if path.is_symlink():
        raise WorkflowError(f"Workflow state must not be a symbolic link: {path}")
    return path


def state_dir(root):
    path = _state_path(root)
    try:
        path.mkdir(exist_ok=True)
    except OSError as error:
        raise WorkflowError(f"Cannot prepare workflow state directory {path}: {error}") from error
    return path


def kit_identity():
    package = Path(__file__).resolve().parent
    files = {}
    for path in sorted(package.rglob("*")):
        relative = path.relative_to(package)
        if "__pycache__" in relative.parts:
            continue
        resource = relative.parts[0] == "resources"
        suffixes = {".md", ".json"} if resource else {".py"}
        if path.suffix in suffixes and path.is_symlink():
            raise WorkflowError(f"Kit identity cannot include a symbolic link: {relative.as_posix()}")
        if path.suffix in suffixes and path.is_file():
            files[relative.as_posix()] = sha256_file(path)
    return {"version": __version__, "sha256": canonical_hash(files), "files": files}


def _plain_project_path(root, value):
    """Protect kit-owned metadata and host destinations from symbolic-link aliases."""
    relative = safe_relative(root, value)
    path = Path(root).resolve()
    for part in PurePosixPath(relative).parts:
        path /= part
        if path.is_symlink():
            raise WorkflowError(f"Workflow path must not contain a symbolic link: {relative}")
    return path


def _binding(root, relative):
    path = _plain_project_path(root, relative)
    if not path.is_file():
        raise WorkflowError(f"Missing workflow binding file: {relative}")
    data = read_json(path)
    if not isinstance(data, dict) or type(data.get("schema_version")) is not int or data["schema_version"] != 1:
        raise WorkflowError(f"Expected a schema_version 1 object in {relative}")
    return data


def _text(value, label):
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise WorkflowError(f"{label} must be a non-empty string")
    return value


def _list(value, label):
    if not isinstance(value, list):
        raise WorkflowError(f"{label} must be a list")
    return value


def _check_definition(name, argv, timeout_seconds):
    validate_id(name)
    if (
        not isinstance(argv, list)
        or not argv
        or not isinstance(argv[0], str)
        or not argv[0].strip()
        or any(not isinstance(argument, str) or not argument or "\x00" in argument for argument in argv)
    ):
        raise WorkflowError(f"Check {name!r} requires an argv list with a non-empty command")
    if type(timeout_seconds) is not int or not 1 <= timeout_seconds <= 86400:
        raise WorkflowError(f"Check {name!r} timeout_seconds must be an integer from 1 to 86400")
    return {"argv": argv, "timeout_seconds": timeout_seconds}


def load_project(root):
    data = _binding(root, ".workflow/project.json")
    validate_id(data.get("id"))
    _text(data.get("name"), "Project name")
    _text(data.get("integration_ref"), "Integration reference")
    safe_relative(root, data.get("blueprint"))
    for rule in _list(data.get("global_rules"), "global_rules"):
        _text(rule, "Global rule")
    checks = data.get("checks")
    if not isinstance(checks, dict):
        raise WorkflowError("checks must be an object")
    for name, check in checks.items():
        if not isinstance(check, dict):
            raise WorkflowError(f"Check {name!r} must be an object")
        _check_definition(name, check.get("argv"), check.get("timeout_seconds"))
    required = _list(data.get("required_checks"), "required_checks")
    for name in required:
        validate_id(name)
        if name not in checks:
            raise WorkflowError(f"Required check is not bound: {name!r}")
    if len(set(required)) != len(required):
        raise WorkflowError("required_checks contains duplicate IDs")
    return data


def load_area(root, area_id):
    validate_id(area_id)
    data = _binding(root, f".workflow/areas/{area_id}/AREA.json")
    if data.get("id") != area_id:
        raise WorkflowError(f"Area ID does not match its directory: {area_id!r}")
    _text(data.get("name"), "Area name")
    _text(data.get("owner"), "Area owner")
    paths = _list(data.get("code_paths"), "code_paths")
    if area_id == "root":
        if paths != ["."] or "container_id" not in data or data["container_id"] is not None:
            raise WorkflowError("The root area requires code_paths ['.'] and a null container_id")
    else:
        validate_id(data.get("container_id"))
        if not paths:
            raise WorkflowError(f"Area {area_id!r} requires at least one code path")
    for path in paths:
        safe_relative(root, path, allow_dot=area_id == "root")
    for dependency in _list(data.get("depends_on"), "depends_on"):
        validate_id(dependency)
    for contract in _list(data.get("contracts"), "contracts"):
        safe_relative(root, contract)
    safe_relative(root, data.get("entry"))
    _list(data.get("derived_from"), "derived_from")
    for capability in _list(data.get("capabilities"), "capabilities"):
        _text(capability, "Capability")
    return data
