import json
import subprocess
import sys

from brownfield_fixture import commit, create, git, put

from devkit.cli import main


def run(*args):
    return main(["brownfield", *map(str, args)])


def test_recovery_scope_and_candidate(tmp_path, capsys):
    src = tmp_path / "old"
    sha = create(src)
    before = git(src, "status", "--porcelain"), git(src, "show-ref")
    dest = tmp_path / "recovery"
    assert run("start", src, dest) == 0
    r = dest / "project"
    assert git(r, "rev-parse", "HEAD") == sha
    assert git(src, "status", "--porcelain") == before[0] and git(src, "show-ref") == before[1]
    assert "field-notes.txt" in (dest / "inventory.json").read_text()
    assert git(r, "bundle", "verify", str(dest / "source.bundle"))
    assert run("start", src, src / "wrong") == 1
    git(src, "remote", "add", "upstream", "https://user:fixture-value@example.invalid/parcel")
    assert run("start", src, tmp_path / "private") == 0
    assert "fixture-value" not in (tmp_path / "private/inventory.json").read_text()
    git(r, "config", "user.email", "owner@example.invalid")
    git(r, "config", "user.name", "Owner")
    picked = git(r, "rev-parse", "origin/approved-export")
    alternate = git(r, "rev-parse", "origin/unapproved-export")
    assert git(r, "show", picked + ":labels/receipt.py") != git(r, "show", alternate + ":labels/receipt.py")
    git(r, "merge", "--no-ff", "--no-edit", picked)
    assert git(r, "merge-base", "--is-ancestor", picked, "HEAD") == ""
    assert (
        subprocess.check_output(
            [sys.executable, "-B", "-c", "from labels.receipt import receipt_text; print(receipt_text(6))"],
            cwd=r,
            text=True,
        ).strip()
        == "fee=6"
    )
    for node in ["domains/rates", "shells/labels"]:
        put(r, "modules/" + node + "/AGENTS.md", "保留旧入口。")
    put(r, "docs/architecture/00-overview.md", "批准夹具 D1。")
    put(
        r,
        "docs/architecture/ownership.toml",
        '[nodes."domains/rates"]\npaths=["rates"]\n[nodes."shells/labels"]\npaths=["labels"]\n',
    )
    put(r, "empty/test_none.py", "# no tests")
    put(r, "skipped/test_skip.py", "import pytest\n@pytest.mark.skip\ndef test_skip(): pass\n")
    base = commit(r, "docs: confirm ownership")
    original = git(r, "rev-parse", "HEAD:rates/price.py")
    ledger = tmp_path / "claims.json"
    claims = [
        {"id": "rates", "revision": base, "inputs": {"rates/price.py": original}},
        {
            "id": "labels",
            "revision": base,
            "inputs": {"labels/receipt.py": git(r, "rev-parse", "HEAD:labels/receipt.py")},
        },
    ]
    ledger.write_text(json.dumps([{**claims[0], "revision": "1" * 40}]))
    assert run("refresh", "--root", r, ledger) == 1
    ledger.write_text(json.dumps(claims))
    assert run("verify", "--root", r) == 1
    for scope, expected in [("empty", 1), ("skipped", 1), ("journey", 0)]:
        assert run("approve", "--root", r, "--scope", scope, "--decision", "fixture D1") == 0
        assert run("verify", "--root", r) == expected
    choices = []
    for branch, node, path in [("fee", "domains/rates", "rates"), ("label", "shells/labels", "labels")]:
        git(r, "switch", "-qc", branch, base)
        put(r, path + "/metadata.py", 'FORMAT = "text"\n')
        choices += ["--select", node + "=" + commit(r, "feat: add format")]
    git(r, "switch", "-qc", "experiment", "fee")
    put(r, "rates/price.py", "def price(weight): return 0\n")
    broken = commit(r, "feat: incompatible quote")
    assert run("refresh", "--root", r, ledger) == 0
    refreshed = capsys.readouterr().out
    assert "rates 需复核" in refreshed and "labels 可复用" in refreshed
    git(r, "switch", "-q", "main")
    assert run("candidate", tmp_path / "bad", "--root", r, "--base", base, "--select", "domains/rates=" + broken) == 1
    assert git(r, "rev-parse", "HEAD") == base
    assert run("candidate", tmp_path / "good", "--root", r, "--base", base, *choices) == 0
    verified = git(tmp_path / "good", "rev-parse", "HEAD")
    assert run("promote", verified, "--root", r) == 1
    assert run("promote", verified, "--root", r, "--yes") == 0
    assert git(r, "rev-parse", "main") == verified
    assert run("status", "--root", r) == 0
    assert run("refresh", "--root", r, ledger) == 0 and "可复用" in capsys.readouterr().out
