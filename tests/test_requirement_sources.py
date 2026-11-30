import json

import pytest
from brownfield_fixture import git, put
from intake_fixture import authorized, cli, output
from test_design_readiness import pass_stage, run, send, start, state
from test_requirements_ledger import LEDGER, STAGE, item, result


def test_private_members_stay_private_and_inaccessible_receipt_fails(repo, tmp_path, monkeypatch):
    authorized(repo, tmp_path, monkeypatch)
    raw = tmp_path / "secret.md"
    private_text = "Confidential words to never reproduce"
    raw.write_text(private_text)
    receipt = output(cli(repo, "receive", raw))
    put(repo, "facts.md", "Permitted summary only.")
    pass_stage(repo, 0, f'[[sources]]\nid="input"\nintake="{receipt["id"]}"\nauthority="user-expression"')
    oid = receipt["members"][0]["sha256"]
    put(repo, LEDGER, item("R1", oid, member="", status="selected"))
    stage = STAGE.replace('"source.txt"', '""').replace("0,12", f"0,{len(private_text)}")
    send(repo, 1, stage)
    detail = result(repo, "--id", "R1")
    assert private_text not in json.dumps(detail)
    assert detail["anchors"]["rows"][0]["locator"] == receipt["id"]
    clone = tmp_path / "independent"
    git(repo, "clone", "-q", str(repo), str(clone))
    failure = run(clone, "requirements", "--id", "R1")
    assert failure.returncode and "当前收件权限域没有这个来源号" in failure.stderr and not failure.stdout


@pytest.mark.parametrize("authority", [None, "unknown", "implementation", "x" * 40000])
def test_user_claim_needs_classified_authority(repo, authority):
    source = start(repo)
    if authority:
        source += f'authority="{authority}"\n'
    pass_stage(repo, 0, source)
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    put(repo, LEDGER, item("R1", oid, status="selected"))
    send(repo, 1, STAGE)
    assert state(repo)["status"] == "blocked"
    failure = run(repo, "requirements", "--id", "R1")
    assert failure.returncode and len(failure.stderr) < 1024


@pytest.mark.parametrize("private", [False, True])
def test_anchors_must_start_and_end_on_readable_utf8(repo, tmp_path, monkeypatch, private):
    authorized(repo, tmp_path, monkeypatch)
    data = "退款规则"
    put(repo, "facts.md", "owner specified refund rules")
    src = tmp_path / "input.md" if private else repo / "source.txt"
    src.write_text(data)
    if private:
        receipt = output(cli(repo, "receive", src))
        source = f'intake="{receipt["id"]}"'
        member, oid = "", receipt["members"][0]["sha256"]
    else:
        source = 'path="source.txt"'
        member, oid = "source.txt", git(repo, "hash-object", "source.txt")
    pass_stage(repo, 0, '[[sources]]\nid="input"\nauthority="user-expression"\n' + source)
    stage = STAGE.replace('member = "source.txt"', f'member = "{member}"')
    for span in ("1,6", "0,5", "3,9"):
        put(repo, LEDGER, item("R1", oid, status="selected", span=span, member=member))
        send(repo, 1, stage)
        outcome = run(repo, "requirements", "--id", "R1")
        if span == "3,9":
            assert state(repo)["status"] == "needs-review" and not outcome.returncode, outcome.stderr
            start_byte, end_byte = json.loads(outcome.stdout)["anchors"]["rows"][0]["range"]
            if private:
                text = output(
                    cli(
                        repo,
                        "read",
                        receipt["id"],
                        "--member",
                        "",
                        "--offset",
                        start_byte,
                        "--limit",
                        end_byte - start_byte,
                    )
                )["text"]
            else:
                text = git(repo, "cat-file", "blob", oid).encode()[start_byte:end_byte].decode()
            assert text == "款规"
        else:
            assert state(repo)["status"] == "blocked" and outcome.returncode


def test_public_item_in_mixed_clone_is_only_an_item_check(repo, tmp_path, monkeypatch):
    authorized(repo, tmp_path, monkeypatch)
    src = tmp_path / "restricted"
    src.write_text("secret")
    receipt = output(cli(repo, "receive", src))
    source = start(repo) + 'authority="user-expression"\n'
    source += f'[[sources]]\nid="private"\nintake="{receipt["id"]}"'
    pass_stage(repo, 0, source)
    oid = git(repo, "rev-parse", "HEAD:source.txt")
    rows = item("R1", oid, status="selected") + item(
        "PRIVATE", receipt["members"][0]["sha256"], source="private", member="", origin="inference"
    )
    put(repo, LEDGER, rows)
    extra = '[[coverage]]\nsource="private"\nmember=""\nranges=[[0,6]]\nrequirements=[]\nfinding="restricted"\n'
    pass_stage(repo, 1, STAGE + extra)
    clone = tmp_path / "clone"
    git(repo, "clone", "-q", str(repo), str(clone))
    scoped = result(clone, "--id", "R1")
    assert scoped["validation_scope"] == "item" and scoped["item"]["id"] == "R1"
    assert "private" not in json.dumps(scoped) and receipt["id"] not in json.dumps(scoped)
    assert run(clone, "requirements", "--id", "PRIVATE").returncode
    assert run(clone, "requirements").returncode and state(clone)["status"] == "blocked"
