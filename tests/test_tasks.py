import concurrent.futures
import tempfile
import unittest
from pathlib import Path

from workflowkit.common import WorkflowError, git, head_sha, read_json, sha256_file, state_dir, write_json
from workflowkit.project import add_area, bind_check, init_project, install_skills
from workflowkit.tasks import check_scope, checkpoint, close_task, get_task, start_task, task_context


class TaskTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name).resolve()
        self.root = self.directory / "source"
        self.root.mkdir()
        init_project(self.root, "sample", "Sample project")
        git(self.root, "config", "user.name", "Task Tests")
        git(self.root, "config", "user.email", "tasks@example.invalid")
        git(self.root, "config", "commit.gpgsign", "false")
        for name in ("first", "second"):
            (self.root / name).mkdir()
            (self.root / name / "code.txt").write_text(name + "\n", encoding="utf-8")
        (self.root / "contract.md").write_text("Original contract\n", encoding="utf-8")
        add_area(self.root, "first", "First", ["first"], contracts=["contract.md"])
        add_area(self.root, "second", "Second", ["second"])
        bind_check(self.root, "smoke", ["git", "status", "--short"])
        self.commit(self.root, "Initialize test project")

    def commit(self, root, message):
        git(root, "add", "--all")
        git(root, "commit", "--quiet", "-m", message)
        return head_sha(root)

    def start(self, task_id="alpha", area="first", **kwargs):
        return start_task(self.root, task_id, area, "Make a change", "Update behavior", ["Observe expected output"], **kwargs)

    def test_creates_worktree_at_current_integration_target_and_freezes_inputs(self):
        original = head_sha(self.root)
        git(self.root, "branch", "operator", original)
        (self.root / "contract.md").write_text("Updated contract\n", encoding="utf-8")
        integration = self.commit(self.root, "Advance main")
        git(self.root, "switch", "operator")
        task = self.start()
        workspace = Path(task["worktree"])
        self.assertEqual(workspace, self.directory / "source-work" / "alpha")
        self.assertEqual(task["base_sha"], integration)
        self.assertEqual(task["target_ref"], "refs/heads/main")
        self.assertEqual(task["branch"], "task/sample/first/int/alpha")
        self.assertEqual(head_sha(workspace), integration)
        self.assertEqual(head_sha(self.root), original)
        self.assertEqual(git(self.root, "status", "--porcelain"), "")
        self.assertEqual(get_task(workspace, "alpha"), task)
        self.assertTrue((state_dir(self.root) / "tasks" / "alpha.json").is_file())
        refs = {entry["path"]: entry["sha256"] for entry in task["input_refs"]}
        self.assertEqual(refs["contract.md"], sha256_file(workspace / "contract.md"))
        self.assertNotEqual(refs["contract.md"], sha256_file(self.root / "contract.md"))
        self.assertEqual(task["first_check"]["argv"], ["git", "status", "--short"])
        self.assertTrue(check_scope(self.root, "alpha")["ok"])

    def test_concurrent_writers_only_one_wins_and_close_keeps_worktree(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(self.start, task_id) for task_id in ("alpha", "beta")]
        outcomes = []
        for future in futures:
            try:
                outcomes.append(future.result())
            except WorkflowError as error:
                self.assertIn("overlaps active task", str(error))
        self.assertEqual(len(outcomes), 1)
        first = outcomes[0]
        other_area = self.start("gamma", "second")
        self.assertEqual(other_area["status"], "active")
        with self.assertRaisesRegex(WorkflowError, "overlaps active task"):
            self.start("rooting", "root")
        result = close_task(self.root, first["id"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["manifest_sha256"], first["manifest_sha256"])
        self.assertTrue(Path(first["worktree"]).is_dir())
        self.assertEqual(close_task(self.root, first["id"]), result)
        self.assertEqual(self.start("delta")["status"], "active")

    def test_distinct_root_tasks_conflict_even_with_disjoint_write_allow(self):
        self.start("alpha", "root", allow=["first"])
        with self.assertRaisesRegex(WorkflowError, "overlaps active task"):
            self.start("beta", "root", allow=["second"])

    def test_rejects_unsafe_paths_without_creating_branch_or_overwriting(self):
        with self.assertRaisesRegex(WorkflowError, "inside an existing worktree"):
            self.start(workspace=self.root / "nested")
        with self.assertRaisesRegex(WorkflowError, "nonempty subset"):
            self.start(allow=["second"])
        with self.assertRaisesRegex(WorkflowError, "stay within"):
            self.start(inputs=["../outside.txt"])
        with self.assertRaisesRegex(WorkflowError, "tracked regular file"):
            self.start(inputs=["unknown.txt"])
        occupied = self.directory / "occupied"
        occupied.mkdir()
        marker = occupied / "keep.txt"
        marker.write_text("keep", encoding="utf-8")
        with self.assertRaisesRegex(WorkflowError, "already exists"):
            self.start(workspace=occupied)
        alias = self.directory / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(WorkflowError, "inside an existing worktree"):
            self.start(workspace=alias / "nested")
        self.assertEqual(marker.read_text(encoding="utf-8"), "keep")
        self.assertFalse((self.directory / "source-work").exists())
        self.assertEqual(git(self.root, "branch", "--list", "task/*"), "")
        task = self.start(workspace=Path("../placed"))
        with self.assertRaisesRegex(WorkflowError, "inside an existing worktree"):
            self.start("beta", "second", workspace=Path(task["worktree"]) / "nested")

    def test_rejects_existing_branch_and_keeps_it_untouched(self):
        existing = "task/sample/first/int/alpha"
        base = head_sha(self.root)
        git(self.root, "branch", existing, base)
        with self.assertRaisesRegex(WorkflowError, "Task branch already exists"):
            self.start()
        self.assertEqual(head_sha(self.root, existing), base)
        self.assertFalse((self.directory / "source-work").exists())

    def test_rejects_destination_in_unrelated_git_repository(self):
        unrelated = self.directory / "other-project"
        unrelated.mkdir()
        git(unrelated, "init", "--quiet", "-b", "main")
        with self.assertRaisesRegex(WorkflowError, "another Git repository"):
            self.start(workspace=unrelated / "new" / "worktree")
        self.assertEqual(git(self.root, "branch", "--list", "task/*"), "")
        self.assertFalse((unrelated / "new").exists())

    def checkout_hook(self, script):
        hooks = self.directory / "hooks"
        hooks.mkdir(exist_ok=True)
        git(self.root, "config", "core.hooksPath", str(hooks))
        hook = hooks / "post-checkout"
        hook.write_text("#!/bin/sh\n" + script, encoding="utf-8")
        hook.chmod(0o755)
        return hook

    def test_failed_clean_checkout_is_rolled_back_and_can_retry(self):
        hook = self.checkout_hook("exit 15\n")
        with self.assertRaisesRegex(WorkflowError, "Git worktree failed"):
            self.start()
        self.assertFalse((self.directory / "source-work" / "alpha").exists())
        self.assertEqual(git(self.root, "branch", "--list", "task/*"), "")
        with self.assertRaisesRegex(WorkflowError, "record is missing"):
            get_task(self.root, "alpha")
        hook.unlink()
        self.assertEqual(self.start()["status"], "active")

    def test_failed_checkout_preserves_files_written_by_hook(self):
        (self.root / ".gitignore").write_text("local-output.txt\n", encoding="utf-8")
        base = self.commit(self.root, "Ignore local output")
        self.checkout_hook("printf 'keep this' > local-output.txt\nexit 15\n")
        with self.assertRaisesRegex(WorkflowError, "contains untracked files"):
            self.start()
        workspace = self.directory / "source-work" / "alpha"
        self.assertEqual((workspace / "local-output.txt").read_text(encoding="utf-8"), "keep this")
        self.assertEqual(head_sha(workspace), base)
        self.assertEqual(head_sha(self.root, "task/sample/first/int/alpha"), base)
        with self.assertRaisesRegex(WorkflowError, "record is missing"):
            get_task(self.root, "alpha")

    def test_rejects_old_binding_or_noncurrent_sha(self):
        old = head_sha(self.root)
        git(self.root, "branch", "old-configuration", old)
        bind_check(self.root, "second-check", ["git", "status"])
        current = self.commit(self.root, "Update project binding")
        with self.assertRaisesRegex(WorkflowError, "Stale base.*project.json"):
            self.start(base_ref="old-configuration")
        with self.assertRaisesRegex(WorkflowError, "current integration target"):
            self.start(base_ref=old)
        self.assertFalse((self.directory / "source-work").exists())
        self.assertEqual(self.start(base_ref=current)["base_sha"], current)

    def test_rejects_old_area_binding_and_project_kit_lock(self):
        old = head_sha(self.root)
        git(self.root, "branch", "old-area", old)
        area_path = self.root / ".workflow" / "areas" / "first" / "AREA.json"
        area = read_json(area_path)
        area["owner"] = "updated-owner"
        write_json(area_path, area)
        area_commit = self.commit(self.root, "Update area binding")
        git(self.root, "branch", "old-kit-lock", area_commit)
        install_skills(self.root, "codex")
        self.commit(self.root, "Install project skills")
        with self.assertRaisesRegex(WorkflowError, "Stale base.*AREA.json"):
            self.start(base_ref="old-area")
        with self.assertRaisesRegex(WorkflowError, "Stale base.*kit.lock.json"):
            self.start(base_ref="old-kit-lock")

    def test_scope_checks_all_layers_and_both_rename_paths(self):
        workspace = Path(self.start()["worktree"])
        git(workspace, "mv", "second/code.txt", "first/moved.txt")
        (workspace / "first" / "code.txt").write_text("unstaged\n", encoding="utf-8")
        odd_filename = " leading space\npath.txt"
        (workspace / odd_filename).write_text("untracked\n", encoding="utf-8")
        scope = check_scope(self.root, "alpha")
        self.assertFalse(scope["ok"])
        self.assertEqual(scope["layers"]["staged"], ["first/moved.txt", "second/code.txt"])
        self.assertEqual(scope["layers"]["unstaged"], ["first/code.txt"])
        self.assertEqual(scope["layers"]["untracked"], [odd_filename])
        self.assertEqual(scope["violations"], [odd_filename, "second/code.txt"])
        git(workspace, "commit", "--quiet", "-m", "Move between areas")
        scope = check_scope(self.root, "alpha")
        self.assertEqual(scope["layers"]["committed"], ["first/moved.txt", "second/code.txt"])
        self.assertFalse(scope["layers"]["staged"])
        self.assertIn("second/code.txt", scope["violations"])

    def test_symlink_allow_cannot_alias_other_scope_and_changed_link_is_reported(self):
        (self.root / "first" / "alias").symlink_to("../second", target_is_directory=True)
        self.commit(self.root, "Add internal symbolic link")
        with self.assertRaisesRegex(WorkflowError, "symbolic link"):
            self.start(allow=["first/alias"])
        workspace = Path(self.start()["worktree"])
        (workspace / "first" / "bad-link").symlink_to(self.directory, target_is_directory=True)
        self.assertEqual(check_scope(self.root, "alpha")["violations"], ["first/bad-link"])

    def test_checkpoints_resume_with_pinned_inputs_and_host_lock(self):
        install_skills(self.root, "codex")
        self.commit(self.root, "Install Codex skills")
        task = self.start(host="codex")
        workspace = Path(task["worktree"])
        self.assertFalse(task_context(self.root, "alpha")["warnings"])
        (workspace / "contract.md").write_text("Task worktree edit\n", encoding="utf-8")
        (workspace / "first" / "draft.txt").write_text("draft\n", encoding="utf-8")
        saved = checkpoint(workspace, "alpha", "Read the contract", "Finish the draft", "Review compatibility")
        self.assertEqual(saved["dirty_paths"], ["contract.md", "first/draft.txt"])
        self.assertEqual(saved["head_sha"], task["base_sha"])
        skill = workspace / ".agents" / "skills" / "workflow-area-work" / "SKILL.md"
        skill.write_text("modified\n", encoding="utf-8")
        bound_lock = self.root / ".workflow" / "kit.lock.json"
        lock = read_json(bound_lock)
        lock["hosts"].clear()
        write_json(bound_lock, lock)
        context = task_context(self.root, "alpha")
        self.assertEqual(context["task"], task)
        self.assertEqual(context["checkpoint"], saved)
        self.assertEqual(context["current_head_sha"], task["base_sha"])
        self.assertIn("Finish the draft", context["text"])
        self.assertIn(str(skill), context["text"])
        self.assertIn("Review compatibility", context["text"])
        self.assertIn("contract.md", context["text"])
        self.assertTrue(any("kit 锁" in warning for warning in context["warnings"]))
        self.assertTrue(any("Installed skill differs" in warning for warning in context["warnings"]))
        self.assertTrue(any("工作区输入有改动" in warning for warning in context["warnings"]))
        close_task(self.root, "alpha", "abandoned")
        with self.assertRaisesRegex(WorkflowError, "already closed"):
            checkpoint(self.root, "alpha", "Done", "Continue")

    def test_context_available_after_clean_worktree_is_removed(self):
        task = self.start()
        worktree = Path(task["worktree"])
        saved = checkpoint(worktree, "alpha", "Setup", "Resume here")
        git(self.root, "worktree", "remove", str(worktree))
        result = task_context(self.root, "alpha")
        self.assertEqual(result["checkpoint"], saved)
        self.assertIn("Resume here", result["text"])
        self.assertTrue(any("missing or moved" in warning for warning in result["warnings"]))
        self.assertIsNone(result["current_head_sha"])
        with self.assertRaisesRegex(WorkflowError, "missing or moved"):
            check_scope(self.root, "alpha")


if __name__ == "__main__":
    unittest.main()
