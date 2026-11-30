"""Fixed-revision exports, private evidence boundaries and offline receipt/diagram views."""

import json

from blueprint_fixture import AREAS, view
from brownfield_fixture import commit, git, put
from test_design_readiness import run, send, start

from devkit.core import blueprint_html
from devkit.runtime import brownfield_gate


def test_offline_pinned_legacy_and_source_privacy(repo, tmp_path):
    body = start(repo)
    path = "docs/architecture/terms.md"
    alias = "docs/architecture/copied.md"
    private = "VERY_PRIVATE_SOURCE"
    put(repo, "source.txt", private)
    put(repo, path, "# 备选方案\n\n| 选择 | 原因 |\n|---|---|\n| 向上合并 | <script>demo</script> |\n")
    put(repo, alias, private)
    send(repo, 0, 'missing=["需补来源许可"]\n' + body)
    send(repo, 3, AREAS, inputs=(path, alias))
    revision = git(repo, "rev-parse", "HEAD")
    dest = tmp_path / "offline"
    argv = ["design", "blueprint", "--out", str(dest), "--include-doc", path]
    assert run(repo, *argv).returncode == 0
    payload = json.loads((dest / "blueprint.json").read_bytes())
    assert payload["revision"] == revision and len(payload["stages"]) == 10
    assert payload["stages"][0]["status"] == "needs-review"
    assert payload["stages"][3]["status"] == "upstream-unverified"
    assert payload["stages"][5]["upstream"] == "not-cleared"
    page = (dest / "index.html").read_text()
    assert "向上合并" in page and "&lt;script&gt;" in page and "<script" not in page
    assert private not in page and private not in (dest / "blueprint.json").read_text()
    assert page.index('href="#S3">funds') < page.index('<section id="S0">')
    assert run(repo, *argv, "--check").returncode == 0
    assert run(repo, "design", "blueprint", "--include-doc", alias).returncode == 1
    put(repo, path, "# local dirty\n")
    assert run(repo, *argv, "--check").returncode == 0
    assert git(repo, "rev-parse", "HEAD") == revision
    (dest / "index.html").write_text("user modification")
    assert run(repo, *argv).returncode == 1
    assert (dest / "index.html").read_text() == "user modification"
    commit(repo, "docs: revise public analysis")
    assert run(repo, *argv, "--check").returncode == 1


def test_late_candidate_and_release_receipts(repo):
    base = git(repo, "rev-parse", "HEAD")
    put(repo, "modules/demo/result.py", "value = 1")
    tested = commit(repo, "feat: record public result")
    dest = brownfield_gate.store(repo) / "candidates" / (tested + ".json")
    data = {
        "revision": tested,
        "base": base,
        "selected": {"demo": tested},
        "passed": True,
        "full_tests": ["unstructured"],
    }
    brownfield_gate.save(dest, data)
    assert view(repo)["stages"][8]["status"] == "blocked"
    data["full_tests"] = [
        "测试：通过（通过 3，失败 0，错误 0，跳过 1，用时 0.7s，退出码 0）",
        "完整日志：/private/SECRET.log",
    ]
    brownfield_gate.save(dest, data)
    candidate = view(repo)
    assert candidate["stages"][7]["groups"]["候选 Git 差异"][0]["changed_count"] == 1
    assert candidate["stages"][8]["status"] == "candidate-tests-passed"
    assert "SECRET" not in json.dumps(candidate)
    put(
        repo,
        "release.lock",
        "release: 1.0.0\nmodules:\n  demo: 1.0.0\n"
        f"verified_by: modules/integration/tests @ {tested} (passed=3, skipped=1)\n",
    )
    released = commit(repo, "chore: record local release")
    assert view(repo)["stages"][9]["status"] == "not-reached"
    git(repo, "tag", "release/v1.0.0", released)
    final = view(repo)
    assert final["stages"][9]["status"] == "local-release-snapshot"
    assert final["stages"][9]["groups"]["本地发布快照"][0]["tested"] == tested
    assert final["stages"][8]["status"] == "candidate-tests-passed"


def test_private_intake_alias_and_incomplete_later_area(repo, tmp_path, monkeypatch):
    from intake_fixture import authorized, cli, output

    authorized(repo, tmp_path, monkeypatch)
    raw = tmp_path / "unpublished-note.md"
    raw.write_text("Confidential original, never export as a design document.")
    received = output(cli(repo, "receive", raw))
    put(repo, "facts.md", "项目事实摘要")
    send(repo, 0, '[[sources]]\nid="private"\nintake="' + received["id"] + '"\n')
    base = git(repo, "rev-parse", "HEAD")
    alias = "docs/architecture/alias.md"
    put(repo, alias, raw.read_text())
    public = "docs/architecture/debrief.md"
    put(repo, public, "# 公开设计结论\n改为单一主责。")
    send(repo, 3, '[[areas]]\nrequirements=["R1"]', inputs=(alias, public))
    projected = view(repo, "--since", base)
    assert projected["stages"][3]["status"] == "upstream-unverified"
    assert raw.read_text() not in json.dumps(projected) and received["id"] not in json.dumps(projected)
    assert run(repo, "design", "blueprint", "--include-doc", alias).returncode == 1
    assert public in view(repo, "--include-doc", public)["documents"]
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "other-host"))
    assert view(repo)["stages"][0]["status"] == "blocked"
    for path in (alias, public):
        result = run(repo, "design", "blueprint", "--include-doc", path)
        assert result.returncode == 1 and "摘要" in result.stderr


def test_offline_tree_folds_only_branches_and_opens_each_level():
    page = blueprint_html.tree(
        [{"id": "root"}, {"id": "part", "parent": "root"}, {"id": "leaf", "title": "A&B", "parent": "part"}]
    )
    assert (
        "<details open><summary>root</summary><ul><li><details open><summary>part</summary>"
        "<ul><li>A&amp;B</li></ul></details></li></ul></details>"
    ) in page


def test_shared_layout_and_offline_diagrams_use_the_fixed_sources(repo, tmp_path):
    flow, seq = "docs/diagrams/context.mmd", "docs/diagrams/receipt.mmd"
    put(
        repo, flow, '%% reads from storage\nflowchart LR\n  cli["Console"] -->|submit| shell\n  shell -.inspect.-> db\n'
    )
    put(repo, seq, "sequenceDiagram\nparticipant C as Caller\nparticipant S as Submit\nC->>S: request\nS-->>C: done\n")
    put(repo, "docs/architecture/layout.toml", f'architecture="{flow}"\nflow="{seq}"\nshared=["docs","contracts"]\n')
    commit(repo, "docs: register shared layout and two existing diagrams")
    dest = tmp_path / "diagram-view"
    selected = ["--include-doc", flow, "--include-doc", seq]
    assert run(repo, "design", "blueprint", *selected, "--out", str(dest)).returncode == 0
    model = json.loads((dest / "blueprint.json").read_text())
    assert [r["path"] for r in model["stages"][5]["groups"]["设计公共写域"]] == ["docs", "contracts"]
    assert model["diagrams"][flow]["edges"] == [
        {"source": "cli", "target": "shell", "relation": "submit", "line_style": "实线"},
        {"source": "shell", "target": "db", "relation": "inspect", "line_style": "虚线"},
    ]
    assert model["diagrams"][seq]["edges"][1] == {
        "step": 2,
        "source": "S",
        "target": "C",
        "message": "done",
        "line_style": "虚线",
    }
    page = (dest / "index.html").read_text()
    assert "<td>2</td><td>Submit</td><td>Caller</td><td>done</td>" in page
    assert "<td>Console</td><td>shell</td><td>submit</td>" in page and "固定 Mermaid 图源" in page
    put(repo, seq, "sequenceDiagram\nC->>S: first\nalt accepted\nS-->>C: yes\nend\n")
    commit(repo, "docs: introduce a conditional message")
    fallback = view(repo, *selected)
    assert fallback["diagrams"][seq] == {"status": "source-only"}
    assert "alt accepted" in fallback["documents"][seq] and "不支持" in blueprint_html.render(fallback)
