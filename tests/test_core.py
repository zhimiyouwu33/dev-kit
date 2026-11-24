import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from workflowkit import common
from workflowkit.common import (
    WorkflowError,
    canonical_hash,
    git,
    head_sha,
    kit_identity,
    load_area,
    load_project,
    read_json,
    require_clean,
    safe_relative,
    sha256_file,
    state_dir,
    write_json,
)
from workflowkit.project import add_area, bind_check, doctor, init_project, install_skills, status


class CoreTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.scratch = Path(temporary.name)
        self.repo = self.scratch / "project with spaces"

    def initialize(self):
        init_project(self.repo, "example", "示例项目")

    def commit(self):
        git(self.repo, "add", "--all")
        git(self.repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "Fixture")

    def test_init_preserves_existing_project_and_commit(self):
        self.repo.mkdir()
        git(self.repo, "init", "--initial-branch=main")
        originals = {"AGENTS.md": b"Project rules\n", "CLAUDE.md": b"Local guidance\n", "seed.py": b"pass\n"}
        for file, payload in originals.items():
            (self.repo / file).write_bytes(payload)
        self.commit()
        original_sha = head_sha(self.repo)
        self.initialize()
        self.assertEqual(head_sha(self.repo), original_sha)
        for file, payload in originals.items():
            self.assertEqual((self.repo / file).read_bytes(), payload)
        project = load_project(self.repo)
        area = load_area(self.repo, "root")
        self.assertEqual(project["name"], "示例项目")
        self.assertEqual(area["code_paths"], ["."])
        for path in (project["blueprint"], area["entry"], ".workflow/INDEX.md", ".workflow/kit.lock.json"):
            self.assertTrue((self.repo / path).is_file())
        lock = self.repo / ".workflow/kit.lock.json"
        digest = sha256_file(lock)
        with self.assertRaises(WorkflowError):
            self.initialize()
        self.assertEqual(sha256_file(lock), digest)

    def test_init_reserves_existing_workflow_and_rejects_nested_repos(self):
        self.repo.mkdir()
        reserved = self.repo / ".workflow"
        reserved.mkdir()
        with self.assertRaises(WorkflowError):
            self.initialize()
        self.assertFalse((self.repo / ".git").exists())
        self.assertEqual(list(reserved.iterdir()), [])
        reserved.rmdir()
        init_project(self.repo, "example", "Example", "refs/heads/stable")
        self.assertEqual(git(self.repo, "symbolic-ref", "HEAD"), "refs/heads/stable")
        with self.assertRaises(WorkflowError):
            head_sha(self.repo)
        nested = self.repo / "nested"
        nested.mkdir()
        with self.assertRaises(WorkflowError):
            init_project(nested, "nested", "Nested")
        self.assertEqual(list(nested.iterdir()), [])
        report = status(self.repo)
        self.assertTrue(report["ok"], report)
        self.assertIsNone(report["head_sha"])

    def test_status_discovers_active_and_closed_tasks_and_reports_bad_records(self):
        self.initialize()
        self.commit()
        state = state_dir(self.repo)
        state.rmdir()
        self.assertEqual(status(self.repo)["tasks"], [])
        self.assertFalse(state.exists())

        tasks = state / "tasks"
        checkpoints = state / "checkpoints"
        tasks.mkdir(parents=True)
        checkpoints.mkdir()
        active = {
            "id": "active-task",
            "area_id": "root",
            "title": "Implement fixture",
            "status": "active",
            "worktree": str(self.scratch / "linked checkout"),
            "base_sha": head_sha(self.repo),
        }
        closed = {**active, "id": "closed-task", "title": "Finish fixture", "status": "completed"}
        for task in (active, closed):
            write_json(tasks / f"{task['id']}.json", {**task, "schema_version": 1})
        write_json(
            checkpoints / "active-task.json",
            {"schema_version": 1, "task_id": "active-task", "next_step": "Run checks"},
        )
        (tasks / "broken.json").write_text("invalid JSON", encoding="utf-8")
        report = status(self.repo)
        self.assertEqual(report["tasks"], [{**active, "next_step": "Run checks"}, closed])
        self.assertTrue(any("broken.json" in warning for warning in report["warnings"]))
        self.assertTrue(report["ok"])
        require_clean(self.repo)

    def test_safe_relative_detects_restricted_components_and_links(self):
        self.initialize()
        outside = self.scratch / "outside"
        outside.mkdir()
        inside = self.repo / "src"
        inside.mkdir()
        (self.repo / "link").symlink_to(outside, target_is_directory=True)
        (outside / "back").symlink_to(inside, target_is_directory=True)
        (self.repo / "alias").symlink_to(inside, target_is_directory=True)
        (self.repo / "meta").symlink_to(self.repo / ".git", target_is_directory=True)
        (self.repo / "loop").symlink_to("loop")
        self.assertEqual(safe_relative(self.repo, "./src//a.txt"), "src/a.txt")
        self.assertEqual(safe_relative(self.repo, "alias/a.txt"), "alias/a.txt")
        self.assertEqual(safe_relative(self.repo, ".", allow_dot=True), ".")
        for path in (
            ".", "", "../outside", "src/../../outside", "/etc", "C:/path", r"C:\path",
            ".git/config", "src/.Git/config", "meta/config", "link/back/a.txt", "link/missing", "loop",
        ):
            with self.subTest(path=path), self.assertRaises(WorkflowError):
                safe_relative(self.repo, path)

    def test_area_writes_reject_conflicts_before_creating_any_files(self):
        self.initialize()
        (self.repo / "src").mkdir()
        (self.repo / "alias").symlink_to("src", target_is_directory=True)
        alpha = add_area(self.repo, "alpha", "Alpha", ["./src//"], owner="Project engineer")
        self.assertEqual(alpha["code_paths"], ["src"])
        self.assertEqual(load_area(self.repo, "alpha")["owner"], "Project engineer")
        for area_id, paths, dependencies in (
            ("alpha", ["different"], []),
            ("child", ["src/child"], []),
            ("alias", ["alias"], []),
            ("missing", ["new"], ["absent"]),
            ("self", ["new"], ["self"]),
            ("repeated", ["two", "./two"], []),
            ("escape", ["../outside"], []),
        ):
            with self.subTest(area_id=area_id), self.assertRaises(WorkflowError):
                add_area(self.repo, area_id, area_id, paths, depends_on=dependencies)
        folders = self.repo / ".workflow/areas"
        self.assertEqual(sorted(path.name for path in folders.iterdir()), ["alpha", "root"])
        self.assertTrue(doctor(self.repo)["ok"])

    def test_doctor_reports_bad_merged_graph_and_missing_references(self):
        self.initialize()
        add_area(self.repo, "alpha", "Alpha", ["module"])
        add_area(self.repo, "beta", "Beta", ["elsewhere"], depends_on=["alpha"])
        alpha = load_area(self.repo, "alpha")
        beta = load_area(self.repo, "beta")
        alpha["depends_on"] = ["beta", "absent"]
        alpha["container_id"] = "beta"
        beta["container_id"] = "alpha"
        beta["code_paths"] = ["module/submodule"]
        beta["contracts"] = ["absent-contract.md"]
        write_json(self.repo / ".workflow/areas/alpha/AREA.json", alpha)
        write_json(self.repo / ".workflow/areas/beta/AREA.json", beta)
        report = doctor(self.repo)
        self.assertFalse(report["ok"])
        errors = "\n".join(report["errors"])
        for phrase in ("dependency cycle", "container cycle", "paths overlap", "missing area", "contract is missing"):
            self.assertIn(phrase, errors)

    def test_bind_check_validates_and_updates_required_set(self):
        self.initialize()
        valid = ["{python}", "-m", "unittest"]
        bind_check(self.repo, "unit", valid, timeout_seconds=40)
        bind_check(self.repo, "unit", valid, timeout_seconds=50)
        self.assertEqual(load_project(self.repo)["required_checks"], ["unit"])
        bind_check(self.repo, "unit", ["true"], required=False)
        updated = load_project(self.repo)
        self.assertEqual(updated["required_checks"], [])
        self.assertEqual(updated["checks"]["unit"]["argv"], ["true"])
        for argv, timeout in (([], 1), ("echo hi", 1), ([""], 1), (["x", 5], 1), (valid, True), (valid, 86401)):
            with self.subTest(argv=argv, timeout=timeout), self.assertRaises(WorkflowError):
                bind_check(self.repo, "invalid", argv, timeout_seconds=timeout)
        self.assertEqual(load_project(self.repo), updated)

    def test_git_cleanliness_and_shared_state_across_worktrees(self):
        self.initialize()
        (self.repo / ".gitignore").write_text("build/\n", encoding="utf-8")
        self.commit()
        ignored = self.repo / "build"
        ignored.mkdir()
        (ignored / "log").write_text("ignored", encoding="utf-8")
        require_clean(self.repo)
        tracked = self.repo / "candidate"
        tracked.write_text("untracked", encoding="utf-8")
        with self.assertRaises(WorkflowError):
            require_clean(self.repo)
        git(self.repo, "add", "candidate")
        with self.assertRaises(WorkflowError):
            require_clean(self.repo)
        self.commit()
        worktree = self.scratch / "linked checkout"
        git(self.repo, "worktree", "add", "--detach", str(worktree))
        self.assertEqual(state_dir(worktree), state_dir(self.repo))
        require_clean(worktree)

    def test_git_cleanliness_rejects_index_flags_that_hide_tracked_mutations(self):
        self.initialize()
        tracked = self.repo / "tracked file"
        tracked.write_text("committed content\n", encoding="utf-8")
        self.commit()
        for flag in ("skip-worktree", "assume-unchanged"):
            with self.subTest(flag=flag):
                git(self.repo, "update-index", f"--{flag}", "--", tracked.name)
                tracked.write_text("hidden changed content\n", encoding="utf-8")
                self.assertEqual(git(self.repo, "status", "--porcelain=v1"), "")
                with self.assertRaisesRegex(WorkflowError, "skip-worktree or assume-unchanged"):
                    require_clean(self.repo)
                git(self.repo, "update-index", f"--no-{flag}", "--", tracked.name)
                tracked.write_text("committed content\n", encoding="utf-8")
                require_clean(self.repo)

    def test_skill_install_is_idempotent_and_preserves_host_files(self):
        self.initialize()
        existing = {".claude/settings.json": b'{"permissions": {"allow": []}}\n', ".agents/config.toml": b"\n"}
        for relative, payload in existing.items():
            file = self.repo / relative
            file.parent.mkdir()
            file.write_bytes(payload)
        codex = install_skills(self.repo, "codex")
        claude = install_skills(self.repo, "claude")
        self.assertTrue(codex["files"])
        self.assertTrue(claude["files"])
        lock_path = self.repo / ".workflow/kit.lock.json"
        digest = sha256_file(lock_path)
        self.assertEqual(install_skills(self.repo, "codex")["created"], [])
        self.assertEqual(sha256_file(lock_path), digest)
        lock = read_json(lock_path)
        self.assertEqual(lock["hosts"]["codex"]["files"], codex["files"])
        for host, path in ((codex, ".agents/skills/workflow-"), (claude, ".claude/skills/workflow-")):
            for relative, fingerprint in host["files"].items():
                self.assertTrue(relative.startswith(path))
                self.assertEqual(sha256_file(self.repo / relative), fingerprint)
        for relative, payload in existing.items():
            self.assertEqual((self.repo / relative).read_bytes(), payload)
        self.assertTrue(doctor(self.repo)["ok"])
        altered = self.repo / next(iter(codex["files"]))
        altered.write_text("user content", encoding="utf-8")
        self.assertFalse(doctor(self.repo)["ok"])
        with self.assertRaises(WorkflowError):
            install_skills(self.repo, "codex")
        self.assertEqual(altered.read_text(encoding="utf-8"), "user content")
        self.assertEqual(sha256_file(lock_path), digest)

    def test_skill_install_conflict_and_symlink_leave_no_other_writes(self):
        self.initialize()
        lock_path = self.repo / ".workflow/kit.lock.json"
        kit = read_json(lock_path)["kit"]
        last_source = sorted(path for path in kit["files"] if path.startswith("resources/skills/"))[-1]
        conflict = self.repo / ".agents" / last_source.removeprefix("resources/")
        conflict.parent.mkdir(parents=True)
        conflict.write_bytes(b"user edits")
        with self.assertRaises(WorkflowError):
            install_skills(self.repo, "codex")
        self.assertEqual(list((self.repo / ".agents").rglob("*.md")), [conflict])
        outside = self.scratch / "external"
        outside.mkdir()
        (self.repo / ".claude").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(WorkflowError):
            install_skills(self.repo, "claude")
        self.assertFalse(list(outside.iterdir()))
        self.assertEqual(read_json(lock_path)["hosts"], {})

    def test_json_writes_do_not_clobber_new_identity_or_symbolic_link(self):
        self.repo.mkdir()
        original = self.repo / "metadata.json"
        write_json(original, {"message": "原件"}, exclusive=True)
        with self.assertRaises(WorkflowError):
            write_json(original, {"message": "replacement"}, exclusive=True)
        alias = self.repo / "alias.json"
        alias.symlink_to(original)
        with self.assertRaises(WorkflowError):
            write_json(alias, {"message": "replacement"})
        self.assertEqual(read_json(original), {"message": "原件"})
        original.write_text('{"same": true, "same": false}', encoding="utf-8")
        with self.assertRaises(WorkflowError):
            read_json(original)

    def test_kit_identity_hashes_only_package_code_and_bundled_resources(self):
        package = self.scratch / "fake-package"
        resources = package / "resources"
        cache = package / "__pycache__"
        resources.mkdir(parents=True)
        cache.mkdir()
        files = {
            package / "common.py": "python",
            package / "notes.md": "outside resources",
            resources / "skill.md": "bundled Markdown",
            resources / "profile.json": '{"test": true}',
            resources / "setup.py": "not packaged",
            cache / "stale.py": "cache",
        }
        for path, content in files.items():
            path.write_text(content, encoding="utf-8")
        with patch.object(common, "__file__", str(package / "common.py")):
            identity = kit_identity()
            self.assertEqual(set(identity["files"]), {"common.py", "resources/skill.md", "resources/profile.json"})
            self.assertEqual(identity["sha256"], canonical_hash(identity["files"]))
            files[cache / "stale.py"] = "cache changed"
            (cache / "stale.py").write_text("cache changed", encoding="utf-8")
            self.assertEqual(kit_identity(), identity)
            (resources / "skill.md").write_text("kit changed", encoding="utf-8")
            self.assertNotEqual(kit_identity()["sha256"], identity["sha256"])
