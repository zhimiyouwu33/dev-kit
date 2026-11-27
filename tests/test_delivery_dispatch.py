"""One authority with two ready tickets in the same area, using fresh CLI processes."""

import json
import subprocess
import sys

from brownfield_fixture import commit, git
from design_pilot import PORT
from test_r2_tickets import BOOK, confirm_book, prepare


def brief(p, root):
    result = p.run("brief", "--root", root)
    return json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]


def test_cold_and_reused_ticket(tmp_path, monkeypatch):
    p = prepare(tmp_path)
    root = p.root
    path = root / BOOK
    text = path.read_text()
    second = text.split("[[tickets]]")[-1].split("```")[0]
    second = second.replace("labels/receipt.py", "labels/lookup.py")
    path.write_text(text.replace("\n```\n", "\n[[tickets]]" + second.replace('id = "T2"', 'id = "T3"') + "```\n"))
    confirm_book(root)
    base = commit(root, "docs: record two ready tickets for one region")
    p.approve("fixture: one book with two ready tickets")
    tree = p.worktree(PORT)

    def dispatch(ticket, *options, expected=0):
        return p.run("spawn", PORT, "--ticket", ticket, "--root", root, *options, expected=expected)

    for ticket, options in (("T2", []), ("T3", ["--reuse"])):
        if options:
            dispatch(ticket, *options, expected=1)
            monkeypatch.setenv("DEVKIT_SESSION_ID", "old-writer")
            p.run("spawn", "--root", tree, "--stop-writer", "--receiver", "lead", "--decision", "old writer stopped")
            monkeypatch.setenv("DEVKIT_SESSION_ID", "lead")
        launch = dispatch(ticket, *options)
        hook = subprocess.run(
            [sys.executable, tree / "toolkit/scripts/session_brief.py"],
            cwd=tree,
            input=json.dumps({"cwd": str(tree / "modules" / PORT)}),
            text=True,
            capture_output=True,
            check=True,
        )
        injected = json.loads(hook.stdout)["hookSpecificOutput"]["additionalContext"]
        for message in (launch.stdout, brief(p, tree), brief(p, tree / "modules" / PORT), injected):
            for field in (
                f"本次派发票：{ticket}（父票 P1",
                f"git show {base}:{BOOK}",
                BOOK.replace("tasks.md", "delta.md"),
                f"写域：modules/{PORT}、labels",
                "成果：labels/" + ("receipt.py" if ticket == "T2" else "lookup.py"),
                "前置：T1:result",
                f"区域验收：modules/{PORT}",
                "父票共同验收：journey/test_parcel.py",
            ):
                assert field in message
        assert "本次派发票" not in brief(p, root)
        assert git(tree, "status", "--porcelain") == ""
        if ticket == "T2":
            dispatch("T3", "--dry-run", "--reuse")
            dispatch("T1", "--reuse", expected=1)
            assert "本次派发票：T2" in brief(p, tree)
    (tree / "labels" / "progress.txt").write_text("saved progress")
    later = commit(tree, "feat: save in-flight work")
    assert later in brief(p, tree) and "本次派发票：T3" in brief(p, tree)
    (tree / BOOK).write_text((tree / BOOK).read_text() + "\nChanged work order.\n")
    for committed in (False, True):
        if committed:
            commit(tree, "docs: change the local ticket authority")
        assert "请重新派发" in brief(p, tree) and "本次派发票" not in brief(p, tree)
    git(tree, "checkout", "--detach", "HEAD")
    stopped = brief(p, tree)
    assert "请停止施工" in stopped and "本次派发票：" not in stopped
    git(tree, "switch", "feat/" + PORT.replace("/", "-"))
    git(tree, "update-ref", "-d", "refs/worktree/devkit-dispatch")
    assert "缺少派发引用" in brief(p, tree)
