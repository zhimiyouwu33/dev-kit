"""在独立 Codex 会话中整理一条反馈。只返回草稿建议。"""

import json
import os
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

from devkit.core.templates import BASE_ROOT


def agent_env(home):
    env = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "SSL_CERT_FILE", "SSL_CERT_DIR") if k in os.environ}
    env.update(HOME=str(home), CODEX_HOME=str(Path(os.getenv("CODEX_HOME") or Path.home() / ".codex").resolve()))
    return env


def suggest(record):
    role = tomllib.loads((BASE_ROOT / "toolkit/generated/codex-agents/devkit-feedback.toml").read_text())
    executable = shutil.which("codex")
    if not executable:
        raise ValueError("未找到 Codex，原始草稿已保留")
    keys = ["owner", "title", "summary"]
    schema = {
        "type": "object",
        "additionalProperties": False,
        "properties": {key: {"type": "string"} for key in keys},
        "required": keys,
    }
    schema["properties"]["owner"]["enum"] = ["kit", "project", "unknown"]
    with tempfile.TemporaryDirectory(prefix="devkit-feedback-") as tmp:
        work = Path(tmp)
        output = work / "answer.json"
        spec = work / "schema.json"
        spec.write_text(json.dumps(schema))
        args = [
            executable,
            "exec",
            "--skip-git-repo-check",
            "--ignore-user-config",
            "--ephemeral",
            "-s",
            "read-only",
            "-m",
            role["model"],
            "-c",
            "model_reasoning_effort=" + role["model_reasoning_effort"],
            "-c",
            "project_doc_max_bytes=0",
            "--output-schema",
            str(spec),
            "-o",
            str(output),
        ]
        for feature in ("shell_tool", "unified_exec", "apps", "plugins", "hooks", "memories", "multi_agent"):
            args.extend(["--disable", feature])
        selected = {k: record[k] for k in ("id", "owner", "kind", "version", "description")}
        prompt = role["developer_instructions"] + "\n输入资料\n" + json.dumps(selected, ensure_ascii=False)
        result = subprocess.run(
            [*args, "-"],
            cwd=work,
            env=agent_env(work),
            input=prompt,
            text=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=180,
        )
        if result.returncode:
            raise ValueError(f"独立 Codex 整理失败（退出 {result.returncode}），原始草稿已保留")
        data = json.loads(output.read_text())
        if set(data) != set(keys) or data["owner"] not in schema["properties"]["owner"]["enum"]:
            raise ValueError("助手输出格式不符")
        if not all(isinstance(data[key], str) and data[key].strip() for key in keys):
            raise ValueError("助手输出不完整")
        return {**data, "model": role["model"], "effort": role["model_reasoning_effort"]}
