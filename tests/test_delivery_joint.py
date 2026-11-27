"""Real branch tips, content-pinned settlement and a subsequent consumer in its own worktree."""

import hashlib
import json
import subprocess
import sys

import pytest
from brownfield_fixture import commit, git, put
from design_pilot import CORE, PORT, Pilot

PRICE = "rates/price.py"
RECEIPT = "labels/receipt.py"
JOINT = "modules/integration/tests/receipt_cases.py"
FIRST = f"modules/{CORE}/changes/add-bulk"
NEXT = f"modules/{PORT}/changes/add-lookup"


def confirm(root, folder, parent, journey, rows, delta):
    text = f'# 交付范围\n```devkit-tickets\nparent="{parent}"\njourney="{journey}"\n'
    for key, node, state, path, blob, needs in rows:
        text += f'[[tickets]]\nid="{key}"\nnode="{node}"\nstate="{state}"\nresult="{path}"\n'
        text += f'blob="{blob}"\nneeds={json.dumps(needs)}\n'
    put(root, folder + "/tasks.md", text + "```\n")
    put(root, folder + "/delta.md", delta)
    put(
        root,
        folder + "/proposal.md",
        "# 大件运费\n- 状态：已确认\n- 确认：隔离夹具负责人\n"
        + "- 已核规格："
        + git(root, "hash-object", folder + "/delta.md")
        + "\n- 已核票据："
        + git(root, "hash-object", folder + "/tasks.md")
        + "\n",
    )


@pytest.mark.parametrize("label_amount", [39, 40], ids=["journey-fails", "settles"])
def test_joint_tips_and_dependent_consumer(tmp_path, label_amount, monkeypatch):
    p = Pilot(tmp_path / "pilot", "existing", [sys.executable, "-B", "-m", "devkit"])
    p.setup()
    p.draft()
    r = p.root

    def first(a="", b="", state="ready"):
        rows = [("T1", CORE, state, PRICE, a, []), ("T2", PORT, "ready", RECEIPT, b, [])]
        confirm(r, FIRST, "P1", JOINT, rows, "# 大件回执\n重量 11 的大件应产生 bulk=40。\n")

    def spawn(node, ticket, *args, expected=0):
        return p.run("spawn", node, "--root", r, "--ticket", ticket, *args, expected=expected)

    put(
        r,
        JOINT,
        """import subprocess
import sys
from pathlib import Path

def test_bulk(tmp_path):
    root = Path(__file__).resolve().parents[3]
    out = tmp_path / "receipt"
    subprocess.run([sys.executable, root / "parcel.py", "11", out], check=True)
    assert out.read_text() == "bulk=40"
""",
    )
    price = (
        (r / PRICE)
        .read_text()
        .replace("    return weight * 3", "    if weight == 11:\n        return bulk_rate()\n    return weight * 3")
    )
    price_bytes = (price + "\ndef bulk_rate():\n    return 40\n").encode()
    receipt = (
        (r / RECEIPT)
        .read_text()
        .replace(
            '    return f"fee={amount}"',
            f'    if amount == {label_amount}:\n        return f"bulk={{amount}}"\n    return f"fee={{amount}}"',
        )
    )
    receipt_bytes = receipt.encode()
    expected_a_blob = hashlib.sha1(b"blob " + str(len(price_bytes)).encode() + b"\0" + price_bytes).hexdigest()
    expected_b_blob = hashlib.sha1(b"blob " + str(len(receipt_bytes)).encode() + b"\0" + receipt_bytes).hexdigest()
    first(expected_a_blob, expected_b_blob, "ready")
    confirm(
        r,
        NEXT,
        "P2",
        "journey/test_parcel.py",
        [("T3", PORT, "ready", RECEIPT, "", ["T1:result"])],
        "# 查询费率\n从交付的定价实现查询大件费用。\n",
    )
    layout = r / "docs/architecture/layout.toml"
    layout.write_text(
        f'candidate_tests=["{JOINT}"]\nticket_books=["{FIRST}/tasks.md","{NEXT}/tasks.md"]\n'
        + layout.read_text().replace(
            '["rates/record.py", "labels/client.py", "labels/tests"]', '["rates/price.py", "labels/receipt.py"]'
        )
    )
    base = commit(r, "docs: plan bulk pricing and dependent lookup")
    p.synthetic_review()
    p.approve("synthetic settlement case")
    assert "实现前置尚未完成" in spawn(PORT, "T3", expected=1).stderr
    spawn(CORE, "T1")
    spawn(PORT, "T2")
    a, b = p.worktree(CORE), p.worktree(PORT)
    price = (
        (a / PRICE)
        .read_text()
        .replace("    return weight * 3", "    if weight == 11:\n        return bulk_rate()\n    return weight * 3")
    )
    put(a, PRICE, price + "\ndef bulk_rate():\n    return 40\n")
    receipt = (
        (b / RECEIPT)
        .read_text()
        .replace(
            '    return f"fee={amount}"',
            f'    if amount == {label_amount}:\n        return f"bulk={{amount}}"\n    return f"fee={{amount}}"',
        )
    )
    put(b, RECEIPT, receipt)
    first_a = commit(a, "feat: calculate bulk rate")
    first_b = commit(b, "feat: format bulk receipts")
    a_blob = git(a, "rev-parse", f"{first_a}:{PRICE}")
    b_blob = git(b, "rev-parse", f"{first_b}:{RECEIPT}")
    assert a_blob != git(r, "rev-parse", f"HEAD:{PRICE}") and b_blob != git(r, "rev-parse", f"HEAD:{RECEIPT}")
    assert a_blob == expected_a_blob == git(a, "rev-parse", f"{first_a}:{PRICE}")
    assert b_blob == expected_b_blob == git(b, "rev-parse", f"{first_b}:{RECEIPT}")
    p.run("design", "verify", "--root", r)
    tips = {CORE: git(a, "rev-parse", "HEAD"), PORT: git(b, "rev-parse", "HEAD")}
    assert git(r, "merge-base", *tips.values()) == base and len(set(tips.values())) == 2
    assert [git(r, "diff", "--name-only", base, tip) for tip in tips.values()] == [PRICE, RECEIPT]
    p.run("design", "verify", "--root", b)
    assert "固定基点读不到必要成果 T1" in spawn(PORT, "T3", "--base", tips[PORT], "--reuse", expected=1).stderr

    def candidate(name, selected, expected=0):
        args = [arg for node in selected for arg in ("--select", f"{node}={tips[node]}")]
        return p.run(
            "brownfield",
            "candidate",
            tmp_path / name,
            "--base",
            base,
            "--root",
            r,
            "--close",
            "P1",
            *args,
            expected=expected,
        )

    for node, absent in ((CORE, "T2"), (PORT, "T1")):
        assert f"未纳入必要子项：{absent}" in candidate("only-" + absent, [node], expected=1).stderr
    both = candidate("joint", tips, expected=int(label_amount != 40))
    sha = git(tmp_path / "joint", "rev-parse", "HEAD")
    record = json.loads((r / ".git/devkit/brownfield/candidates" / (sha + ".json")).read_text())
    assert git(r, "rev-parse", "HEAD") == base
    if label_amount != 40:
        assert not record["passed"] and JOINT in both.stdout + both.stderr
        p.run("brownfield", "promote", sha, "--yes", "--root", r, expected=1)
        assert git(r, "rev-parse", "HEAD") == base
        return
    assert record["passed"] and record["selected"] == tips
    closure = record["closed"]
    assert closure["parent"] == "P1" and closure["children"] == ["T1", "T2"] and closure["journey"] == JOINT
    assert closure["tests"][0]["counts"]["passed"] == 1
    p.run("brownfield", "promote", sha, "--yes", "--root", r)
    p.run("design", "verify", "--root", r)
    p.run("design", "advance", PORT, "--root", r)
    git(b, "merge", "--ff-only", sha)
    monkeypatch.setenv("DEVKIT_SESSION_ID", "session-T2")
    p.run("spawn", "--stop-writer", "--receiver", "lead", "--decision", "T2 delivery handed back", "--root", b)
    monkeypatch.setenv("DEVKIT_SESSION_ID", "lead")
    first(a_blob, b_blob, "done")
    settled = commit(r, "docs: record completed bulk tasks")
    p.run("design", "verify", "--root", r)
    git(b, "merge", "--ff-only", settled)
    git(b, "sparse-checkout", "set", "--cone", "labels", "docs", "modules")
    assert not (b / PRICE).exists() and git(b, "status", "--porcelain") == ""
    missing = spawn(PORT, "T3", "--reuse", "--base", settled, expected=1)
    assert "实际工作树缺少固定前置成果" in missing.stderr and PRICE in missing.stderr
    git(b, "sparse-checkout", "disable")
    ready = spawn(PORT, "T3", "--reuse", "--base", settled)
    assert f"前置成果 T1：{PRICE} @ {a_blob}（工单 {FIRST}/tasks.md）" in ready.stdout
    git(b, "sparse-checkout", "set", "--cone", "labels", "docs", "modules")
    assert "实际工作树缺少固定前置成果" in p.run("brief", "--root", b).stdout
    git(b, "sparse-checkout", "disable")
    assert git(b, "hash-object", PRICE) == a_blob
    put(
        b,
        RECEIPT,
        (b / RECEIPT).read_text()
        + "\ndef bulk_lookup():\n    from rates.price import bulk_rate\n    return label(bulk_rate())\n",
    )
    commit(b, "feat: use delivered bulk rate")
    answer = subprocess.check_output(
        [sys.executable, "-B", "-c", "from labels.receipt import bulk_lookup; print(bulk_lookup())"], cwd=b, text=True
    )
    assert answer.strip() == "bulk=40" and git(r, "rev-parse", "HEAD") == settled
