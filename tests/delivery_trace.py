"""Opt-in evidence recorder for scripts/check-delivery.sh and its synthetic CLI tests."""

import json
import os
import shlex
import subprocess
from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def record_calls(request, monkeypatch):
    output = Path(os.environ["WK_DELIVERY_EVIDENCE"]) / "raw"
    output.mkdir(exist_ok=True)
    path = output / (request.node.name + ".jsonl")
    original = subprocess.run

    def trace(command, *args, **kwargs):
        result = original(command, *args, **kwargs)
        argv = command if isinstance(command, str) else shlex.join(map(str, command))

        def decoded(value):
            return value.decode(errors="replace") if isinstance(value, bytes) else value

        with path.open("a", encoding="utf-8") as stream:
            row = dict(
                command=argv,
                cwd=str(kwargs.get("cwd") or Path.cwd()),
                exit=result.returncode,
                stdout=decoded(result.stdout),
                stderr=decoded(result.stderr),
            )
            print(json.dumps(row, ensure_ascii=False), file=stream)
        return result

    monkeypatch.setattr(subprocess, "run", trace)
