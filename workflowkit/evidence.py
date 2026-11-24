"""Candidate identity and local evidence. These records are not trusted signatures."""

from __future__ import annotations

import contextlib
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import uuid

from .common import (
    WorkflowError, canonical_hash, git, head_sha, kit_identity, load_project,
    read_json, repo_root, require_clean, sha256_file, state_dir, utc_now,
    validate_id, write_json,
)


def _file(path: str | Path, root: Path) -> dict:
    value = Path(path).expanduser()
    value = (root / value).resolve() if not value.is_absolute() else value.resolve()
    if not value.is_file():
        raise WorkflowError(f"需要存在的普通文件: {value}")
    return {"path": str(value), "sha256": sha256_file(value)}


def _directory(root: Path, candidate_id: str) -> Path:
    validate_id(candidate_id)
    return state_dir(root) / "candidates" / candidate_id


@contextlib.contextmanager
def _lock(root: Path, candidate_id: str):
    parent = state_dir(root) / "candidate-locks"
    parent.mkdir(parents=True, exist_ok=True)
    path = parent / f"{validate_id(candidate_id)}.lock"
    try:
        handle = path.open("x", encoding="utf-8")
    except FileExistsError as exc:
        raise WorkflowError(f"候选正被其他进程操作: {candidate_id}；确认进程结束后再手动处理锁 {path}") from exc
    try:
        handle.write(f"pid={os.getpid()}\ncreated_at={utc_now()}\n")
        handle.close()
        yield
    finally:
        path.unlink(missing_ok=True)


def _load(root: Path, candidate_id: str) -> dict:
    manifest = read_json(_directory(root, candidate_id) / "candidate.json")
    if manifest.get("identity_sha256") != canonical_hash(manifest.get("identity")):
        raise WorkflowError("候选清单摘要不匹配；不得把修改后的清单当作原候选")
    if manifest["identity"].get("id") != candidate_id:
        raise WorkflowError("候选ID不匹配")
    return manifest


def _assert_current(root: Path, manifest: dict) -> None:
    identity = manifest["identity"]
    require_clean(root)
    if head_sha(root) != identity["source_sha"]:
        raise WorkflowError("当前HEAD与候选源码不一致；切换到固定提交或创建新候选")
    if canonical_hash(load_project(root)) != identity["project_binding_sha256"]:
        raise WorkflowError("项目检查绑定已改变")
    if sha256_file(root / ".workflow/kit.lock.json") != identity["kit_lock_sha256"]:
        raise WorkflowError("项目kit锁已改变")
    if kit_identity()["sha256"] != identity["kit"]["sha256"]:
        raise WorkflowError("实际工具包内容与候选冻结时不一致")
    for name in ("artifact", "config", "data"):
        item = identity.get(name)
        if item and (not Path(item["path"]).is_file() or sha256_file(Path(item["path"])) != item["sha256"]):
            raise WorkflowError(f"候选{name}内容已经改变或丢失")


def _require_committed_bindings(root: Path, project: dict, lock: dict) -> None:
    """Ignored local metadata must not masquerade as a reproducible source commit."""
    paths = {".workflow/project.json", ".workflow/kit.lock.json", project["blueprint"]}
    for path in (root / ".workflow").rglob("*"):
        if path.is_file():
            paths.add(path.relative_to(root).as_posix())
    for path in (root / ".workflow/areas").glob("*/AREA.json"):
        area = read_json(path)
        paths.update(area.get("contracts", []))
        paths.add(area["entry"])
    for host in lock.get("hosts", {}).values():
        paths.update(host.get("files", {}))
    for relative in sorted(paths):
        from .common import safe_relative
        relative = safe_relative(root, relative)
        actual = root / relative
        if not actual.is_file() or actual.is_symlink():
            raise WorkflowError(f"候选依赖的绑定不是普通文件: {relative}")
        try:
            committed = git(root, "rev-parse", "--verify", f"HEAD:{relative}")
            kind = git(root, "cat-file", "-t", committed)
            local = git(root, "hash-object", f"--path={relative}", "--", str(actual))
        except WorkflowError as exc:
            raise WorkflowError(f"候选源码提交缺少绑定/合同文件: {relative}") from exc
        if kind != "blob" or local != committed:
            raise WorkflowError(f"绑定/合同文件与候选提交不一致: {relative}")


def freeze(root: Path, candidate_id: str, artifact: str, config: str,
           entry: str, data: str | None = None) -> dict:
    root = repo_root(root)
    validate_id(candidate_id)
    require_clean(root)
    project = load_project(root)
    required = project.get("required_checks", [])
    if not required or not all(name in project.get("checks", {}) for name in required):
        raise WorkflowError("冻结前必须绑定至少一个必需检查；不能以空检查集判定通过")
    if not isinstance(entry, str) or not entry.strip():
        raise WorkflowError("需要可供检查命令使用的真实入口 entry")
    from .project import doctor
    health = doctor(root)
    if not health.get("ok"):
        raise WorkflowError("项目绑定无效: " + "; ".join(health.get("errors", [])))
    lock = read_json(root / ".workflow/kit.lock.json")
    _require_committed_bindings(root, project, lock)
    actual_kit = kit_identity()
    if lock.get("kit", {}).get("sha256") != actual_kit["sha256"]:
        raise WorkflowError("实际kit与项目锁不一致；审查升级后再显式更新项目锁")
    identity = {
        "schema_version": 1, "id": candidate_id, "project_id": project["id"],
        "source_sha": head_sha(root), "artifact": _file(artifact, root),
        "config": _file(config, root), "data": _file(data, root) if data else None,
        "entry": entry, "project_binding_sha256": canonical_hash(project),
        "kit_lock_sha256": sha256_file(root / ".workflow/kit.lock.json"),
        "kit": actual_kit, "checks": project["checks"],
        "required_checks": required, "frozen_at": utc_now(),
    }
    manifest = {"identity": identity, "identity_sha256": canonical_hash(identity)}
    with _lock(root, candidate_id):
        directory = _directory(root, candidate_id)
        if directory.exists():
            raise WorkflowError(f"候选已存在，不可覆盖: {candidate_id}")
        directory.mkdir(parents=True)
        write_json(directory / "candidate.json", manifest, exclusive=True)
    return manifest


def _argv(identity: dict, command: list[str]) -> list[str]:
    values = {
        "{python}": sys.executable, "{artifact}": identity["artifact"]["path"],
        "{config}": identity["config"]["path"], "{entry}": identity["entry"],
        "{data}": identity["data"]["path"] if identity.get("data") else "",
    }
    return [values.get(arg, arg) for arg in command]


def run_check(root: Path, candidate_id: str, name: str) -> dict:
    root = repo_root(root)
    with _lock(root, candidate_id):
        manifest = _load(root, candidate_id)
        identity = manifest["identity"]
        if name not in identity["checks"]:
            raise WorkflowError(f"候选未绑定该检查: {name}")
        _assert_current(root, manifest)
        binding = identity["checks"][name]
        command = _argv(identity, binding["argv"])
        runs = _directory(root, candidate_id) / "runs"
        sequences = []
        for path in runs.glob("*/started.json"):
            previous = read_json(path)
            sequence = previous.get("sequence")
            if type(sequence) is not int or sequence < 1:
                raise WorkflowError("运行顺序记录无效；保留证据并创建新候选")
            sequences.append(sequence)
        sequence = max(sequences, default=0) + 1
        run_id = uuid.uuid4().hex
        directory = runs / run_id
        directory.mkdir(parents=True)
        log = directory / "output.log"
        env = os.environ.copy()
        env.update({
            "WORKFLOW_CANDIDATE": candidate_id,
            "WORKFLOW_SOURCE_SHA": identity["source_sha"],
            "WORKFLOW_ARTIFACT": identity["artifact"]["path"],
            "WORKFLOW_CONFIG": identity["config"]["path"],
            "WORKFLOW_ENTRY": identity["entry"],
            "WORKFLOW_DATA": identity["data"]["path"] if identity.get("data") else "",
        })
        started = utc_now()
        start_record = {"run_id": run_id, "sequence": sequence, "check": name,
                        "candidate_sha256": manifest["identity_sha256"], "started_at": started}
        write_json(directory / "started.json", start_record, exclusive=True)
        errors = []
        code = None
        with log.open("wb") as stream:
            try:
                process = subprocess.Popen(command, cwd=root, env=env, stdout=stream,
                                           stderr=subprocess.STDOUT, start_new_session=(os.name == "posix"))
                try:
                    code = process.wait(timeout=binding.get("timeout_seconds", 120))
                except subprocess.TimeoutExpired:
                    if os.name == "posix":
                        os.killpg(process.pid, signal.SIGKILL)
                    else:
                        process.kill()
                    process.wait()
                    errors.append("检查超时，已终止进程；有外部副作用的项目仍须自行确认状态")
            except OSError as exc:
                errors.append(f"无法启动检查: {exc}")
            except KeyboardInterrupt:
                if 'process' in locals() and process.poll() is None:
                    if os.name == "posix":
                        os.killpg(process.pid, signal.SIGKILL)
                    else:
                        process.kill()
                    process.wait()
                errors.append("检查被中断")
        if code != 0:
            errors.append(f"检查退出码: {code}")
        try:
            _assert_current(root, manifest)
        except WorkflowError as exc:
            errors.append(str(exc))
        record = {
            "schema_version": 1, "run_id": run_id, "check": name, "sequence": sequence,
            "started_sha256": canonical_hash(start_record),
            "candidate_sha256": manifest["identity_sha256"],
            "source_sha": identity["source_sha"], "argv": command,
            "binding_sha256": canonical_hash(binding),
            "started_at": started, "finished_at": utc_now(), "exit_code": code,
            "status": "FAIL" if errors else "PASS", "errors": errors,
            "log": "output.log", "log_sha256": sha256_file(log),
        }
        record["record_sha256"] = canonical_hash(record)
        write_json(directory / "result.json", record, exclusive=True)
        return {**record, "evidence_path": str(directory)}


def _verify(root: Path, candidate_id: str) -> dict:
    manifest = _load(root, candidate_id)
    identity = manifest["identity"]
    errors = []
    try:
        _assert_current(root, manifest)
    except WorkflowError as exc:
        errors.append(str(exc))
    latest = {}
    runs = _directory(root, candidate_id) / "runs"
    sequences = set()
    for directory in sorted(runs.glob("*")):
        if not directory.is_dir() or not (directory / "started.json").is_file() or not (directory / "result.json").is_file():
            errors.append(f"运行{directory.name}: 证据不完整或检查中断，不能沿用旧PASS")
    for path in sorted(runs.glob("*/result.json")):
        record = read_json(path)
        supplied = record.get("record_sha256")
        payload = {k: v for k, v in record.items() if k != "record_sha256"}
        name = record.get("check")
        reasons = []
        start_path = path.parent / "started.json"
        if not start_path.is_file():
            reasons.append("缺少运行开始记录")
            start_record = {}
        else:
            start_record = read_json(start_path)
        sequence = record.get("sequence")
        if type(sequence) is not int or sequence < 1 or sequence in sequences:
            reasons.append("无效或重复运行序号")
            sequence = 0
        else:
            sequences.add(sequence)
        if (record.get("started_sha256") != canonical_hash(start_record)
                or start_record.get("sequence") != sequence
                or start_record.get("run_id") != record.get("run_id")
                or start_record.get("check") != name
                or start_record.get("candidate_sha256") != manifest["identity_sha256"]):
            reasons.append("运行开始记录不匹配")
        if supplied != canonical_hash(payload):
            reasons.append("结果摘要不匹配")
        if name not in identity["checks"]:
            reasons.append("未知检查")
        else:
            binding = identity["checks"][name]
            if record.get("binding_sha256") != canonical_hash(binding):
                reasons.append("命令绑定不匹配")
            if record.get("argv") != _argv(identity, binding["argv"]):
                reasons.append("实际命令不匹配")
        if record.get("candidate_sha256") != manifest["identity_sha256"] or record.get("source_sha") != identity["source_sha"]:
            reasons.append("候选身份不匹配")
        log = path.parent / "output.log"
        if not log.is_file() or record.get("log_sha256") != sha256_file(log):
            reasons.append("原始日志缺失或被修改")
        if record.get("status") == "PASS" and (record.get("exit_code") != 0 or record.get("errors")):
            reasons.append("通过状态与进程结果矛盾")
        if record.get("status") not in ("PASS", "FAIL"):
            reasons.append("无效检查状态")
        if reasons:
            errors.append(f"运行{path.parent.name}: " + "、".join(reasons))
        if name and (name not in latest or sequence > latest[name].get("sequence", 0)):
            latest[name] = record
    checks = {}
    required_records = {}
    for name in identity["required_checks"]:
        record = latest.get(name)
        checks[name] = record.get("status", "FAIL") if record else "NOT_RUN"
        if checks[name] != "PASS":
            errors.append(f"必需检查{name}: {checks[name]}")
        if record:
            required_records[name] = record.get("record_sha256")
    digest = canonical_hash({"candidate": manifest["identity_sha256"], "runs": required_records})
    return {
        "ok": not errors, "candidate_id": candidate_id,
        "candidate_sha256": manifest["identity_sha256"],
        "source_sha": identity["source_sha"], "checks": checks,
        "errors": errors, "verification_sha256": digest,
        "warnings": ["本地检查不验证reviewer身份，也不会自动限制生产部署权限。"]
                    + ([] if identity.get("data") else ["未固定数据文件；外部数据/运行状态须由项目检查另行核验。"]),
    }


def verify(root: Path, candidate_id: str) -> dict:
    root = repo_root(root)
    with _lock(root, candidate_id):
        return _verify(root, candidate_id)


def accept(root: Path, candidate_id: str, reviewer: str, note: str) -> dict:
    root = repo_root(root)
    if not reviewer.strip() or not note.strip():
        raise WorkflowError("回执需要reviewer及明确的审核说明；程序不会自动代签")
    with _lock(root, candidate_id):
        result = _verify(root, candidate_id)
        if not result["ok"]:
            raise WorkflowError("候选检查未通过: " + "; ".join(result["errors"]))
        receipt = {
            "schema_version": 1, "candidate_id": candidate_id,
            "candidate_sha256": result["candidate_sha256"],
            "verification_sha256": result["verification_sha256"],
            "reviewer": reviewer, "note": note, "accepted_at": utc_now(),
            "trust": "local-self-attestation",
        }
        path = _directory(root, candidate_id) / "reviews" / f"{uuid.uuid4().hex}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        write_json(path, receipt, exclusive=True)
        return receipt


def record_release(root: Path, version: str, candidate_id: str, previous: str | None = None) -> dict:
    root = repo_root(root)
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", version):
        raise WorkflowError("发布名称只能包含字母、数字、点、横线和下划线，最长80字符")
    with _lock(root, candidate_id):
        result = _verify(root, candidate_id)
        if not result["ok"]:
            raise WorkflowError("拒绝登记未通过的候选: " + "; ".join(result["errors"]))
        reviews = []
        for path in (_directory(root, candidate_id) / "reviews").glob("*.json"):
            receipt = read_json(path)
            if (receipt.get("candidate_sha256") == result["candidate_sha256"] and
                    receipt.get("verification_sha256") == result["verification_sha256"] and
                    receipt.get("reviewer") and receipt.get("note")):
                reviews.append(receipt)
        if not reviews:
            raise WorkflowError("缺少对应本次检查组合的明确审核回执；重新运行检查后须重新审核")
        directory = state_dir(root) / "releases"
        directory.mkdir(parents=True, exist_ok=True)
        if previous:
            if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}", previous) or not (directory / f"{previous}.json").is_file():
                raise WorkflowError("上一发布记录不存在或名称无效")
        manifest = _load(root, candidate_id)
        release = {
            "schema_version": 1, "version": version, "candidate_id": candidate_id,
            "candidate": manifest, "verification": result,
            "review": max(reviews, key=lambda x: x["accepted_at"]),
            "previous": previous, "recorded_at": utc_now(),
            "deployment_status": "NOT_DEPLOYED",
        }
        write_json(directory / f"{version}.json", release, exclusive=True)
        return release


def list_candidates(root: Path) -> list[dict]:
    return [read_json(path) for path in sorted((state_dir(root) / "candidates").glob("*/candidate.json"))]
