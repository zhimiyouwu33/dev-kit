"""Exercise two bounded tasks through dispatch, explicit transfer and joint receipt."""

import hashlib
import json

import pytest
from brownfield_fixture import commit, git
from design_pilot import PORT
from test_r2_tickets import BOOK, confirm_book, prepare

from devkit.core import update_regions
from devkit.runtime import dispatch_context, ticket_lanes


def declared(key, peer, path):
    return {
        "peer": peer,
        "writer": "session-" + key,
        "receiver": "lead",
        "paths": [path],
        "interfaces": [],
        "states": [],
        "resources": [],
        "behaviors": [key],
    }


@pytest.mark.parametrize("field", ["paths", *ticket_lanes.DIMENSIONS])
def test_conflicts_require_serial_dispatch(tmp_path, field):
    one = declared("A", "B", "labels/a.py")
    two = declared("B", "A", "labels/b.py")
    if field == "paths":
        one["paths"] = ["labels"]
    else:
        one[field] = two[field] = ["same"]
    from unittest.mock import patch

    items = {
        key: dict(id=key, node=PORT, book=BOOK, result=p, lane=lane)
        for key, p, lane in (("A", "labels/a.py", one), ("B", "labels/b.py", two))
    }
    with (
        patch.object(ticket_lanes.ticket_gate, "records", return_value=(items, {})),
        patch.object(ticket_lanes.ownership, "load", return_value={PORT: ["labels"]}),
    ):
        with pytest.raises(ValueError, match="串行"):
            ticket_lanes.pair(tmp_path, "base", {}, items["A"])


def test_two_writers_and_joint_delivery(tmp_path, monkeypatch):
    p = prepare(tmp_path)
    r = p.root
    book = '# 双票\n```devkit-tickets\nparent="P1"\njourney="journey/test_parcel.py"\n'
    names = {}
    for key, peer in (("A", "B"), ("B", "A")):
        name = f"labels/{key.lower()}.py"
        data = f"VALUE = '{key}'\n".encode()
        names[key] = (name, data)
        (r / name).write_text("VALUE = None\n")
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        book += f'[[tickets]]\nid="{key}"\nnode="{PORT}"\nstate="ready"\nresult="{name}"\nblob="{blob}"\nneeds=[]\n'
        book += "[tickets.lane]\n" + "".join(f"{k}={json.dumps(v)}\n" for k, v in declared(key, peer, name).items())
    (r / BOOK).write_text(book + "```\n")
    next_change = f"modules/{PORT}/changes/add-next-label"
    next_book = next_change + "/tasks.md"
    next_result = "labels/c.py"
    (r / next_result).write_text("VALUE = None\n")
    (r / next_change).mkdir(parents=True, exist_ok=True)
    next_delta = next_change + "/delta.md"
    (r / next_delta).write_text("# 下一张普通票\n增加一个独立标签结果。\n")
    (r / next_book).write_text(
        f'# 下一张普通票\n```devkit-tickets\nparent="P2"\njourney="journey/test_parcel.py"\n'
        f'[[tickets]]\nid="C"\nnode="{PORT}"\nstate="ready"\nresult="{next_result}"\n'
        f'blob="{git(r, "hash-object", next_result)}"\nneeds=[]\n```\n'
    )
    (r / f"{next_change}/proposal.md").write_text(
        f"# 确认下一张普通票\n- 状态：已确认\n- 确认：受控夹具负责人\n"
        f"- 已核规格：{git(r, 'hash-object', next_delta)}\n- 已核票据：{git(r, 'hash-object', next_book)}\n"
    )
    layout = r / "docs/architecture/layout.toml"
    layout.write_text(
        layout.read_text().replace(f'ticket_books = ["{BOOK}"]', f'ticket_books = ["{BOOK}", "{next_book}"]')
    )
    journey = r / "journey/test_parcel.py"
    with journey.open("a") as stream:
        stream.write("""
def test_combined_label_version():
    import runpy
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    values = tuple(runpy.run_path(str(root / "labels" / (k + ".py")))["VALUE"] for k in ("a", "b"))
    assert values in ((None, None), ("A", "B"))
""")
    confirm_book(r)
    commit(r, "docs: define separate label results")
    p.synthetic_review()
    base = git(r, "rev-parse", "HEAD")
    p.approve("fixture: approved disjoint behaviors and one receiver")
    dirs = {}
    container_identity = None
    for key in ("A", "B"):
        monkeypatch.setenv("DEVKIT_SESSION_ID", "lead")
        p.run("spawn", PORT, "--ticket", key, "--side", "--root", r)
        wt = p.worktree(PORT) / key
        dirs[key] = wt
        current_identity = dispatch_context.directory_identity(wt.parent)
        assert current_identity
        _, dispatch = ticket_lanes.read_pointer(wt)
        assert dispatch["container_identity"] == current_identity
        if container_identity is None:
            container_identity = current_identity
        else:
            assert current_identity == container_identity
        p.run("git", "tidy", "--root", r)
        assert wt.is_dir()
        monkeypatch.setenv("DEVKIT_SESSION_ID", "observer")
        p.run("spawn", "--check-writer", "--root", wt, expected=1)
        assert key in p.run("brief", "--inspect", "--root", wt).stdout
        p.run("spawn", "--transfer", "replacement", "--decision", "request", "--root", wt, expected=1)
        monkeypatch.setenv("DEVKIT_SESSION_ID", "session-" + key)
        p.run("spawn", "--check-writer", "--root", wt)
        if key == "A":
            p.run("spawn", "--stop-writer", "--decision", "finished shift", "--root", wt)
            monkeypatch.setenv("DEVKIT_SESSION_ID", "lead")
            p.run("spawn", "--transfer", "replacement", "--decision", "shift accepted", "--root", wt)
            monkeypatch.setenv("DEVKIT_SESSION_ID", "session-A")
            p.run("spawn", "--check-writer", "--root", wt, expected=1)
            monkeypatch.setenv("DEVKIT_SESSION_ID", "replacement")
            p.run("spawn", "--check-writer", "--root", wt)
        name, data = names[key]
        (wt / name).write_bytes(data)
        commit(wt, "feat: deliver label result")
        p.run("spawn", "--stop-writer", "--decision", "deliver this tip", "--root", wt)
    monkeypatch.setenv("DEVKIT_SESSION_ID", "lead")
    # While these tasks ran the installer advanced only the public infrastructure.
    manifest = r / ".devkit/manifest.json"
    meta = json.loads(manifest.read_text())
    target = {"kind": "git", "url": "file:///fixture", "pin": "a" * 40}
    meta["update_source"] = target
    manifest.write_text(json.dumps(meta))
    latest = commit(r, "chore: install pinned infrastructure")
    update_regions.record_infrastructure(r, base, latest, [".devkit/manifest.json"], target)
    p.run("design", "verify", "--root", r)
    dest = tmp_path / "joint"
    args = ["brownfield", "candidate", dest, "--base", latest, "--root", r, "--close", "P1"]
    selects = [f"{PORT}={ticket_lanes.branch(PORT, k)}" for k in ("A", "B")]
    p.run(*args, "--select", selects[0], expected=1)
    p.run(*args[:-2], "--select", selects[0], "--select", selects[1], expected=1)
    p.run(*args, "--select", selects[0], "--select", selects[1])
    tip = git(dest, "rev-parse", "HEAD")
    for name, data in names.values():
        assert (dest / name).read_bytes() == data
    p.run("brownfield", "promote", tip, "--root", r, "--yes")
    assert git(r, "rev-parse", "HEAD") == tip
    p.run("design", "advance", PORT, "--root", r)
    p.run("design", "verify", "--root", r)
    container = p.worktree(PORT)
    p.run("git", "tidy", "--root", r)
    assert not any(wt.exists() for wt in dirs.values())
    assert not container.exists()
    p.run("spawn", PORT, "--ticket", "C", "--root", r)
    assert p.worktree(PORT).is_dir()


def test_legacy_writer_handoff_on_new_infrastructure(tmp_path, monkeypatch):
    p = prepare(tmp_path)
    r = p.root
    base = git(r, "rev-parse", "HEAD")
    p.approve("fixture: retain old a4 dispatch")
    p.run("spawn", PORT, "--ticket", "T2", "--root", r)
    wt = p.worktree(PORT)
    from devkit.runtime import dispatch_context

    old = dispatch_context.current(wt)
    dispatch_context.save_pointer(wt, {"base": base, "node": PORT, "ticket": "T2"}, old)
    memo = wt / "modules" / PORT / "memory/STATE.md"
    memo.write_text(memo.read_text() + "\nOld writer handoff.\n")
    original_tip = commit(wt, "docs: hand off old task")
    manifest = r / ".devkit/manifest.json"
    target = {"kind": "git", "url": "file:///fixture", "pin": "c" * 40}
    meta = {**json.loads(manifest.read_text()), "update_source": target}
    manifest.write_text(json.dumps(meta))
    latest = commit(r, "chore: record infrastructure receipt")
    update_regions.record_infrastructure(r, base, latest, [".devkit/manifest.json"], target)
    p.run("design", "verify", "--root", r)
    args = [
        "brownfield",
        "candidate",
        tmp_path / "received",
        "--root",
        r,
        "--base",
        latest,
        "--select",
        f"{PORT}={original_tip}",
    ]
    assert "--stop-writer" in p.run(*args, expected=1).stderr
    monkeypatch.setenv("DEVKIT_SESSION_ID", "a4-writer")
    p.run("spawn", "--root", wt, "--stop-writer", "--receiver", "lead", "--decision", "old writer stopped")
    monkeypatch.setenv("DEVKIT_SESSION_ID", "lead")
    p.run("spawn", "--root", wt, "--transfer", "successor", "--decision", "checked original writer")
    memo.write_text(memo.read_text() + "\nSuccessor's pending change.\n")
    monkeypatch.setenv("DEVKIT_SESSION_ID", "a4-writer")
    p.run("git", "checkpoint", PORT, "-m", "docs: stale author", "--root", r, expected=1)
    assert git(wt, "rev-parse", "HEAD") == original_tip and git(wt, "diff", "--cached", "--name-only") == ""
    monkeypatch.setenv("DEVKIT_SESSION_ID", "successor")
    p.run("git", "checkpoint", PORT, "-m", "docs: successor handoff", "--root", r)
    tip = git(wt, "rev-parse", "HEAD")
    p.run("spawn", "--root", wt, "--stop-writer", "--decision", "ready for acceptance")
    p.run("git", "sync", PORT, "--root", r, expected=1)
    assert git(wt, "rev-parse", "HEAD") == tip
    monkeypatch.setenv("DEVKIT_SESSION_ID", "lead")
    args[-1] = f"{PORT}={tip}"
    p.run(*args)
    received = git(tmp_path / "received", "rev-parse", "HEAD")
    p.run("brownfield", "promote", received, "--root", r, "--yes")
    assert (r / memo.relative_to(wt)).read_bytes() == memo.read_bytes()
