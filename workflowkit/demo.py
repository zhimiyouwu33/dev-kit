"""An isolated, real Git + HTTP demonstration; never invokes a paid model."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import textwrap
import zipapp

from .common import WorkflowError, git, head_sha, read_json, state_dir, utc_now, write_json
from . import evidence, project, tasks


STORE = '''import json
from pathlib import Path

def get_record(data_path, version):
    data = json.loads(Path(data_path).read_text(encoding="utf-8"))
    key = data["latest"] if version == "latest" else version
    return data["versions"][key]
'''

RENDER = '''def render(version, record):
    return (f'<h1>固定版本 {version}</h1><p>{record["value"]}</p>'
            f'<a href="/raw/{version}">原值</a> '
            f'<a href="/audit/{version}">审核</a> '
            f'<a href="/batch/{version}">原批次</a>')
'''

SERVER = '''import argparse
import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import sys
from urllib.parse import urlparse
from producer.store import get_record
from portal.render import render

BUILD_SOURCE_SHA = "__BUILD_SHA__"

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

parser = argparse.ArgumentParser()
parser.add_argument("--config", required=True)
parser.add_argument("--data", required=True)
args = parser.parse_args()
config = json.loads(Path(args.config).read_text(encoding="utf-8"))

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        parts = urlparse(self.path).path.strip("/").split("/")
        mime = "application/json"
        if parts == ["__version"]:
            body = json.dumps({"source_sha": BUILD_SOURCE_SHA,
                               "artifact_sha256": digest(sys.argv[0]),
                               "config_sha256": digest(args.config),
                               "data_sha256": digest(args.data)})
        elif len(parts) == 2 and parts[0] in ("view", "raw", "audit", "batch"):
            try:
                record = get_record(args.data, parts[1])
            except KeyError:
                self.send_error(404)
                return
            if parts[0] == "view":
                mime = "text/html"
                body = render(parts[1], record)
            else:
                body = json.dumps(record, ensure_ascii=False)
        else:
            self.send_error(404)
            return
        payload = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

server = ThreadingHTTPServer(("127.0.0.1", config.get("port", 0)), Handler)
print(f"http://127.0.0.1:{server.server_port}", flush=True)
server.serve_forever()
'''

CHECKS = '''import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import urlopen
from producer.store import get_record
from portal.render import render

def read(path):
    with urlopen(os.environ["WORKFLOW_ENTRY"] + path, timeout=5) as response:
        return response.read().decode("utf-8")

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

if sys.argv[1] == "unit":
    record = get_record(os.environ["WORKFLOW_DATA"], "v1")
    assert record["version"] == "v1"
    assert "原值" in render("v1", record)
    print("PASS local unit: store value and link presence")
elif sys.argv[1] == "journey":
    identity = json.loads(read("/__version"))
    assert identity["source_sha"] == os.environ["WORKFLOW_SOURCE_SHA"], identity
    for name in ("artifact", "config", "data"):
        assert identity[name + "_sha256"] == digest(os.environ["WORKFLOW_" + name.upper()]), identity
    first = read("/view/v1")
    refreshed = read("/view/v1")
    assert first == refreshed, "刷新结果变化"
    assert "固定版本 v1" in refreshed and "<p>101.50</p>" in refreshed, refreshed
    links = re.findall(r'href="([^"]+)"', refreshed)
    for link in links:
        raw = json.loads(read(link))
        assert raw["version"] == "v1", ("固定版本丢失", link, raw)
        assert raw["batch"] == "batch-1", raw
        assert raw["value"] == "101.50", raw
        if link == "/audit/v1":
            assert raw["audit"] == "approved", raw
    assert sorted(links) == ["/audit/v1", "/batch/v1", "/raw/v1"], links
    print("PASS HTTP journey: fixed build identity, refresh, raw, audit and batch")
else:
    raise SystemExit("unknown check")
'''


def _write(root: Path, path: str, text: str):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")


def _commit(root: Path, message: str):
    git(root, "add", ".")
    git(root, "commit", "-m", message)


def _build(root: Path, output: Path) -> None:
    with tempfile.TemporaryDirectory() as temporary:
        stage = Path(temporary)
        for name in ("producer", "portal"):
            shutil.copytree(root / name, stage / name, ignore=shutil.ignore_patterns("__pycache__"))
        main = (root / "server.py").read_text(encoding="utf-8").replace("__BUILD_SHA__", head_sha(root))
        (stage / "__main__.py").write_text(main, encoding="utf-8")
        zipapp.create_archive(stage, output)


def _serve(artifact: Path, config: Path, data: Path):
    process = subprocess.Popen([sys.executable, str(artifact), "--config", str(config), "--data", str(data)],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    entry = process.stdout.readline().strip()
    if not entry.startswith("http://127.0.0.1:"):
        error = process.stderr.read() if process.poll() is not None else "startup failed"
        process.terminate()
        process.wait(timeout=5)
        raise WorkflowError(f"示例服务未启动: {error}")
    return process, entry


def _stop(process):
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
    if process.stdout:
        process.stdout.close()
    if process.stderr:
        process.stderr.close()


def run_demo(output: Path) -> dict:
    if output.exists() and any(output.iterdir()):
        raise WorkflowError("演示输出必须是不存在或空的目录；不会覆盖之前的记录")
    output.mkdir(parents=True, exist_ok=True)
    root = output / "web-project"
    project.init_project(root, "demo", "固定文档版本示例")
    git(root, "config", "user.name", "Workflow Demo")
    git(root, "config", "user.email", "workflow-demo@example.invalid")
    _write(root, ".gitignore", "__pycache__/\n*.pyc\n")
    _write(root, "producer/__init__.py", "")
    _write(root, "producer/store.py", STORE)
    _write(root, "portal/__init__.py", "")
    _write(root, "portal/render.py", RENDER)
    _write(root, "server.py", SERVER)
    _write(root, "checks.py", CHECKS)
    _write(root, "contracts/version.md", "# 版本合同\n\n固定v1入口、刷新、原值、审核、原批次必须均为v1及batch-1。latest不能替代固定版本。\n")
    project.add_area(root, "producer", "资料原值", ["producer"], contracts=["contracts/version.md"])
    project.add_area(root, "portal", "版本查询", ["portal"], depends_on=["producer"], contracts=["contracts/version.md"])
    project.bind_check(root, "unit", ["{python}", "checks.py", "unit"])
    project.bind_check(root, "journey", ["{python}", "checks.py", "journey"])
    project.install_skills(root, "codex")
    project.install_skills(root, "claude")
    _commit(root, "demo: common baseline and shared contract")
    base_sha = head_sha(root)
    task_a = tasks.start_task(root, "t001", "producer", "原值读取", "保持固定版本读取", ["v1原值必须为101.50"])
    task_b = tasks.start_task(root, "t002", "portal", "版本页面", "链接保留固定版本", ["刷新及三条原始资料链接均保持v1"])
    work_a, work_b = Path(task_a["worktree"]), Path(task_b["worktree"])
    _write(work_a, "producer/README.md", "# 原值区域\n\n按版本定位，禁止隐式改读latest。\n")
    _write(work_b, "portal/README.md", "# 查询区域\n\n版本ID必须进入可刷新URL和所有原始资料链接。\n")
    checkpoint = tasks.checkpoint(root, "t002", "页面与链接约定已整理，尚未提交", "提交后接回并运行真实HTTP旅程", "不要以局部unit通过代替journey")
    context = tasks.task_context(root, "t002")
    (output / "task-context.md").write_text(context["text"], encoding="utf-8")
    scopes = [tasks.check_scope(root, "t001"), tasks.check_scope(root, "t002")]
    if not all(item["ok"] for item in scopes):
        raise WorkflowError("演示任务范围检查意外失败")
    for work, task in ((work_a, task_a), (work_b, task_b)):
        _commit(work, "demo: isolated area handoff")
        git(root, "merge", "--no-edit", task["branch"])
    tasks.close_task(root, "t001")
    tasks.close_task(root, "t002")

    config = output / "runtime-config.json"
    data = output / "data-snapshot.json"
    write_json(config, {"port": 0})
    write_json(data, {"latest": "v2", "versions": {
        "v1": {"version": "v1", "value": "101.50", "batch": "batch-1", "audit": "approved"},
        "v2": {"version": "v2", "value": "999.00", "batch": "batch-2", "audit": "pending"},
    }})
    good_artifact = output / "good-build.pyz"
    _build(root, good_artifact)
    good_process, good_entry = _serve(good_artifact, config, data)
    try:
        evidence.freeze(root, "c001", str(good_artifact), str(config), good_entry, str(data))
        good_checks = [evidence.run_check(root, "c001", name) for name in ("unit", "journey")]
        good_result = evidence.verify(root, "c001")
        if not good_result["ok"]:
            raise WorkflowError("正确候选未通过: " + str(good_result["errors"]))
        evidence.accept(root, "c001", "demo-simulated-reviewer", "仅演示本地回执登记，不代表真人或独立模型签收。")
        release = evidence.record_release(root, "v0.1.0-demo", "c001")
    finally:
        _stop(good_process)

    bad_render = RENDER.replace('/raw/{version}', '/raw/latest')
    _write(root, "portal/render.py", bad_render)
    _commit(root, "demo: inject lost-version link defect")
    bad_artifact = output / "bad-build.pyz"
    _build(root, bad_artifact)
    bad_process, bad_entry = _serve(bad_artifact, config, data)
    try:
        evidence.freeze(root, "c002", str(bad_artifact), str(config), bad_entry, str(data))
        bad_checks = [evidence.run_check(root, "c002", name) for name in ("unit", "journey")]
        bad_result = evidence.verify(root, "c002")
        blocked = False
        try:
            evidence.record_release(root, "v0.2.0-demo", "c002", "v0.1.0-demo")
        except WorkflowError:
            blocked = True
        if bad_checks[0]["status"] != "PASS" or bad_checks[1]["status"] != "FAIL" or not blocked:
            raise WorkflowError("预设反例未被正确拦截")
    finally:
        _stop(bad_process)

    # The old artifact remains runnable against the unchanged snapshot. No restore/write to business data.
    before_data = hashlib.sha256(data.read_bytes()).hexdigest()
    rollback_process, rollback_entry = _serve(good_artifact, config, data)
    try:
        from urllib.request import urlopen
        with urlopen(rollback_entry + "/raw/v1", timeout=5) as response:
            rollback_value = json.loads(response.read())
        rollback_ok = rollback_value["value"] == "101.50" and before_data == hashlib.sha256(data.read_bytes()).hexdigest()
    finally:
        _stop(rollback_process)
    if not rollback_ok:
        raise WorkflowError("旧产物复读或数据保持不变检查失败")

    legacy = output / "legacy-cli"
    legacy.mkdir()
    _write(legacy, "AGENTS.md", "# Existing project rules\nKeep this original file.\n")
    _write(legacy, "commands/hello.py", "print('legacy CLI')\n")
    original = (legacy / "AGENTS.md").read_bytes()
    project.init_project(legacy, "legacy", "既有CLI映射")
    project.add_area(legacy, "commands", "原命令目录", ["commands"])
    legacy_probe = project.doctor(legacy)
    preserved = (legacy / "AGENTS.md").read_bytes() == original
    if not legacy_probe["ok"] or not preserved:
        raise WorkflowError("既有项目接入破坏了原件")

    archive = output / "evidence"
    shutil.copytree(state_dir(root), archive, ignore=shutil.ignore_patterns("*.lock", "*.tmp"))
    report = {
        "schema_version": 1, "created_at": utc_now(), "ok": True,
        "base_sha": base_sha, "tasks": [task_a, task_b], "scope_checks": scopes,
        "checkpoint": checkpoint, "good_candidate": good_result,
        "bad_candidate": bad_result, "bad_unit_status": bad_checks[0]["status"],
        "bad_journey_status": bad_checks[1]["status"], "bad_release_blocked": blocked,
        "recorded_release": {"version": release["version"], "deployment_status": release["deployment_status"]},
        "rollback_old_artifact_reads_original": rollback_ok,
        "data_sha256_unchanged": before_data == hashlib.sha256(data.read_bytes()).hexdigest(),
        "legacy_cli_original_preserved": preserved, "legacy_cli_doctor": legacy_probe,
        "agent_calls": "NOT_RUN", "review_trust": "simulated-local-attestation",
        "servers": "stopped after checks", "evidence_path": str(archive),
    }
    write_json(output / "report.json", report)
    (output / "report.md").write_text(textwrap.dedent(f'''\
        # 工作流实跑演示

        运行时间：{report["created_at"]}。这份报告由真实 Git、进程和 HTTP 检查生成；没有调用付费模型。

        | 观察项 | 结果 |
        |---|---|
        | 两区域从同一基线启动两个 worktree | PASS · `{base_sha}` |
        | 任务上下文和未提交检查点 | 已生成 `task-context.md` |
        | 两区域写入范围 | PASS |
        | 正确候选 c001：unit + 真实 HTTP 旅程 | PASS |
        | 错误候选 c002：unit | PASS |
        | 错误候选 c002：刷新后原值链接读到 latest | FAIL（预期） |
        | c002 发布登记 | 已拦截 |
        | 重新启动旧产物，读取原版本 | {"PASS" if rollback_ok else "FAIL"} |
        | 数据快照内容 | 保持不变 |
        | 既有 CLI 的 AGENTS.md 和代码路径 | 保留原件 |

        ## 如何检查

        机器记录见 `report.json`。每个候选的 `candidate.json`、原始进程日志、检查结果位于 `evidence/candidates/`。
        示例源码位于 `web-project/`；两个任务工作区位于 `web-project-work/`。
        两个技能宿主的文件已安装到示例项目目录，但实际 Codex/Claude 执行均为 NOT_RUN。

        演示审核者是明确标注的模拟回执；`v0.1.0-demo` 只是本地登记，状态为 NOT_DEPLOYED。
        HTTP 服务在检查后已停止，避免留下后台进程。可手动运行：

        ```sh
        python good-build.pyz --config runtime-config.json --data data-snapshot.json
        ```

        在打印的本地地址后加 `/view/v1` 查看正确页面；将 good-build.pyz 换成 bad-build.pyz 可观察错误链接。
        该回退演示只证明旧产物仍能读取未变更的示例数据，不证明任意业务数据库可以恢复。
        '''), encoding="utf-8")
    return {"ok": True, "report": str(output / "report.md"), "machine_report": str(output / "report.json"),
            "good_candidate": "PASS", "bad_journey": "FAIL (expected)",
            "bad_release_blocked": blocked, "old_artifact_reused": rollback_ok,
            "legacy_original_preserved": preserved, "agent_calls": "NOT_RUN"}
