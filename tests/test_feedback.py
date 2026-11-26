import json
from pathlib import Path
from types import SimpleNamespace

from devkit.cli import main
from devkit.commands import feedback
from devkit.core import feedback_agent
from devkit.core.feedback_store import Store


def test_local_policy_and_scope(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "business"
    root.mkdir()

    def run(*args):
        rc = main(["feedback", "--root", str(root), *args])
        output = capsys.readouterr().out.strip()
        return rc, output

    sent = []

    def send(r, repo, digest, save):
        sent.append((r["id"], repo))
        return "remote-url"

    monkeypatch.setattr(feedback, "send", send)
    rc, ident = run("record", "private log GH_TOKEN=fixture", "--owner", "kit")
    assert rc == 0 and ident in run("list")[1]
    assert run("export", ident)[0] == 1
    prep = ["prepare", ident, "--repo", "test/kit", "--owner", "kit", "--title", "title", "--body"]
    assert run(*prep, "safe", "--shareable")[0] == 0 and not sent
    assert "GH_TOKEN" not in run("export", ident)[1]
    store = Store(root)
    item = store.load(ident)
    item["suggestion"] = {"title": "public title", "summary": "public summary", "owner": "kit"}
    store.save(item)
    suggested = ["prepare", ident, "--repo", "test/kit", "--owner", "kit", "--suggestion"]
    assert run(*suggested, "--shareable")[0] == 1
    assert "public summary" in run(*suggested)[1] and not sent
    assert run("policy", "allow", "--repo", "test/kit", "--kind", "idea")[0] == 0
    run(*prep, "safe")
    run(*prep, "private /home/user/path", "--shareable")
    run(*prep, "one\ntwo", "--shareable")
    run(*prep, "2026-11-26 12:00:03 ERROR user=sample retry=2", "--shareable")
    run(*prep, "safe", "--owner", "project", "--shareable")
    run(*prep, "safe", "--repo", "test/other", "--shareable")
    assert sent == []
    run(*prep, "safe", "--shareable")
    assert sent == [(ident, "test/kit")]
    run("policy", "off")
    run(*prep, "safe", "--shareable")
    assert len(sent) == 1
    store = Store(root)
    assert store.path(ident).stat().st_mode & 0o077 == 0
    root = tmp_path / "unrelated"
    root.mkdir()
    assert run("list") == (0, "") and run("show", ident)[0] == 1


def test_adopted_folder_shares_drafts_with_children(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    project = tmp_path / "product"
    (project / "toolkit").mkdir(parents=True)
    (project / "toolkit/agents.toml").touch()
    sub = project / "source"
    sub.mkdir()
    assert Store(project).directory == Store(sub).directory


def test_agent_receives_only_selected_input(tmp_path, monkeypatch):
    monkeypatch.setenv("GH_TOKEN", "SIMULATED_SENDER_TOKEN")
    monkeypatch.setenv("DEVKIT_PARENT_CHAT", "PARENT_CHAT_MARKER")
    monkeypatch.setattr(feedback_agent.shutil, "which", lambda _: "/test/codex")

    def fake_run(argv, **kw):
        assert kw["cwd"].exists() and kw["env"]["HOME"] == str(kw["cwd"])
        payload = kw["input"] + str(kw["env"]) + str(argv)
        assert all(key not in payload for key in ("SIMULATED_SENDER_TOKEN", "PARENT_CHAT_MARKER", "private-sibling"))
        assert "selected case" in kw["input"] and "--ignore-user-config" in argv and "--ephemeral" in argv
        assert argv[argv.index("-m") + 1] == "gpt-6-luna" and "model_reasoning_effort=high" in argv
        Path(argv[argv.index("-o") + 1]).write_text(json.dumps(dict(owner="unknown", title="a", summary="b")))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(feedback_agent.subprocess, "run", fake_run)
    result = feedback_agent.suggest(
        dict(
            id="123", owner="unknown", kind="bug", version="x", description="selected case", unrelated="private-sibling"
        )
    )
    assert result["effort"] == "high" and result["owner"] == "unknown"


def test_background_entry_isolated_from_consumer_modules(tmp_path, monkeypatch, capsys):
    consumer = tmp_path / "app"
    consumer.mkdir()
    (consumer / "devkit.py").write_text('raise RuntimeError("wrong module")')
    monkeypatch.setenv("GH_TOKEN", "SIMULATED")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    store = Store(consumer)
    launched = []

    def capture(args, **kwargs):
        launched.append(args)
        assert args[1:4] == ["-I", "-m", "devkit"]
        assert kwargs["cwd"] == store.directory and "GH_TOKEN" not in kwargs["env"]
        assert kwargs["env"]["XDG_STATE_HOME"] == str(tmp_path / "state")

    monkeypatch.setattr(feedback.subprocess, "Popen", capture)
    # Store 初始化会调用 git。只测试持久化之后的后台进程启动。
    feedback.record_feedback(
        store, SimpleNamespace(root=consumer, owner="kit", kind="idea", description="x", assist=True)
    )
    ident = capsys.readouterr().out.strip()
    assert store.load(ident)["id"] == launched[0][-1]
