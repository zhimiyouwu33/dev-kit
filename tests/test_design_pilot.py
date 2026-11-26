"""Synthetic decisions exercise the complete commands on real Git worktrees and real behavior."""

from __future__ import annotations

import sys

import pytest
from brownfield_fixture import commit, git, put
from design_pilot import CONTRACT, CORE, NODES, PORT, Pilot

RECORD = """import sqlite3


def submit(db, request_id, amount, role):
    if role != "operator":
        return 403, {"result": "forbidden"}
    if not request_id or type(amount) is not int or amount <= 0:
        return 400, {"result": "invalid"}
    with sqlite3.connect(db, isolation_level="IMMEDIATE") as conn:
        conn.execute("CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, amount INTEGER)")
        cursor = conn.execute("INSERT OR IGNORE INTO receipts VALUES (?, ?)", (request_id, amount))
        if cursor.rowcount == 1:
            return 200, {"result": "accepted"}
        current, = conn.execute("SELECT amount FROM receipts WHERE id = ?", (request_id,)).fetchone()
        if current == amount:
            return 200, {"result": "replay"}
        return 409, {"result": "conflict"}
"""

CLIENT = """import argparse
import json

from CORE.record import submit


def tool(db, request_id, amount, role):
    return submit(db, request_id, amount, role)


def application(db):
    def run(environ, start_response):
        from http import HTTPStatus

        data = json.load(environ["wsgi.input"])
        code, body = submit(db, data["id"], data["amount"], environ["HTTP_X_ROLE"])
        start_response(f"{code} {HTTPStatus(code).phrase}", [("Content-Type", "application/json")])
        return [json.dumps(body).encode()]

    return run


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("db")
    parser.add_argument("request_id")
    parser.add_argument("amount", type=int)
    parser.add_argument("role")
    args = parser.parse_args()
    status, result = submit(args.db, args.request_id, args.amount, args.role)
    print(json.dumps(result))
    raise SystemExit(0 if status == 200 else 2)
"""

USERS = """import io
import json
import sqlite3
import subprocess
import sys
from wsgiref.util import setup_testing_defaults

from PORT.client import application, tool


def test_cli_http_and_agent_share_single_authority(tmp_path):
    db = tmp_path / "receipts.sqlite"
    cli = [sys.executable, "-m", "PORT.client", str(db), "r1", "7"]
    result = subprocess.run(cli + ["operator"], text=True, capture_output=True, check=True)
    assert json.loads(result.stdout) == {"result": "accepted"}

    def http(role, amount):
        status = []
        env = {}
        setup_testing_defaults(env)
        env.update(
            REQUEST_METHOD="POST", PATH_INFO="/receipts", HTTP_X_ROLE=role,
        )
        env["wsgi.input"] = io.BytesIO(json.dumps({"id": "r1", "amount": amount}).encode())
        payload = application(db)(env, lambda line, _: status.append(int(line.split()[0])))
        return status[0], json.loads(b"".join(payload))

    assert http("observer", 7) == (403, {"result": "forbidden"})
    assert http("operator", 7) == (200, {"result": "replay"})
    assert http("operator", 8) == (409, {"result": "conflict"})
    assert tool(db, "r1", 7, "operator") == (200, {"result": "replay"})
    assert tool(db, "invalid", -1, "operator") == (400, {"result": "invalid"})
    assert tool(db, "denied", 9, "observer") == (403, {"result": "forbidden"})
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT id, amount FROM receipts").fetchall() == [("r1", 7)]
"""


def implement(pilot):
    authority = pilot.worktree(CORE)
    put(authority, f"{pilot.core}/record.py", RECORD)
    first = commit(authority, "feat(receipts): persist one authoritative receipt")
    surface = pilot.worktree(PORT)
    put(surface, f"{pilot.ports}/client.py", CLIENT.replace("CORE", pilot.core))
    put(surface, f"{pilot.ports}/tests/test_clients.py", USERS.replace("PORT", pilot.ports))
    second = commit(surface, "feat(clients): exercise three independent callers")
    return first, second


@pytest.mark.parametrize("route", ["new", "existing"])
def test_design_pilot(tmp_path, route):
    fixture = Pilot(tmp_path / route, route, [sys.executable, "-B", "-m", "devkit"])
    fixture.setup()
    before = None
    if route == "existing":
        before = git(fixture.source, "status", "--porcelain"), git(fixture.source, "show-ref")
    fixture.draft()
    root = fixture.root
    inspect = fixture.inspect()
    assert "docs/architecture/layout.toml" in inspect["inputs"]
    fixture.run("design", "approve", "--root", root, "--decision", "fixture", expected=1)
    fixture.run("spawn", CORE, "--root", root, "--force", expected=1)
    assert all(not fixture.worktree(node).exists() for node in NODES)
    assert not git(root, "branch", "--list", "feat/*", "integ/*")
    fixture.synthetic_review()
    assert fixture.inspect()["fingerprint"] == inspect["fingerprint"]
    fixture.approve("Synthetic test approval; no external authorization represented.")
    base = git(root, "rev-parse", "HEAD")

    git(root, "switch", "-qc", "contract-drift")
    put(root, CONTRACT, (root / CONTRACT).read_text() + "\n变更公开合同后需重新批准。\n")
    commit(root, "docs: change the frozen public contract")
    rejected = fixture.run("design", "verify", "--root", root, expected=1)
    assert "审查过期" in rejected.stderr or "输入或独立审核已变化" in rejected.stderr
    git(root, "switch", "-q", "main")

    fixture.dispatch()
    assert [git(fixture.worktree(node), "rev-parse", "HEAD") for node in NODES] == [base, base]
    first, second = implement(fixture)
    wrong = fixture.work / "stray-source"
    git(root, "worktree", "add", "--detach", str(wrong), first)
    put(wrong, f"{fixture.core}/stray.py", "# Outside approved product layout\n")
    bad = commit(wrong, "feat(receipts): add unapproved product path")
    rejected_candidate = fixture.candidate("misaligned", expected=1, select=(bad, second))
    stray = f"{fixture.core}/stray.py"
    assert (rejected_candidate / stray).exists()
    mismatch = fixture.run("design", "reconcile", "--root", rejected_candidate, expected=1)
    assert f"偏离已批准布局：{stray}" in mismatch.stderr
    assert git(root, "rev-parse", "HEAD") == base
    git(root, "worktree", "remove", str(wrong))

    candidate = fixture.candidate(select=(first, second))
    assert git(candidate, "rev-parse", "HEAD") != base
    fixture.run("design", "reconcile", "--root", candidate)
    assert (candidate / fixture.core / "record.py").is_file()
    assert (candidate / fixture.ports / "client.py").is_file()
    assert git(root, "rev-parse", "HEAD") == base
    promoted = git(candidate, "rev-parse", "HEAD")
    fixture.run("brownfield", "promote", promoted, "--root", root, "--yes")
    for node in NODES:
        fixture.run("design", "advance", node, "--root", root)
        regional = "integ/" + node.replace("/", "-")
        assert git(root, "rev-parse", regional) == promoted
    fixture.run("git", "tidy", "--root", root)
    assert all(not fixture.worktree(node).exists() for node in NODES)
    missing = fixture.run("spawn", CORE, "--root", root, "--force", expected=1)
    assert "运行回执" in missing.stderr
    fixture.run("design", "verify", "--root", root)
    assert fixture.inspect()["fingerprint"] == inspect["fingerprint"]
    fixture.run("spawn", CORE, "--root", root)
    assert git(fixture.worktree(CORE), "rev-parse", "HEAD") == promoted
    if before:
        assert (git(fixture.source, "status", "--porcelain"), git(fixture.source, "show-ref")) == before
        assert (candidate / "parcel.py").read_bytes() == (fixture.source / "parcel.py").read_bytes()
