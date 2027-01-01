import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


_HOOK = Path(__file__).resolve().parents[2] / ".claude/hooks/update-base-branch.py"
_SETTINGS = Path(__file__).resolve().parents[2] / ".claude/settings.json"


def _git(directory, *arguments):
    command = ["git", "-C", str(directory), "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()


def _commit(directory, name, text="x"):
    (directory / name).write_text(text)
    _git(directory, "add", name)
    _git(directory, "commit", "-q", "-m", name)
    return _git(directory, "rev-parse", "HEAD")


class UpdateBaseBranchTests(unittest.TestCase):

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name).resolve()
        self.remote = self.folder / "remote"
        self.remote.mkdir()
        _git(self.remote, "init", "-q", "-b", "develop")
        (self.remote / ".agent-kit").mkdir()
        self.old = _commit(self.remote, ".agent-kit/config.json", json.dumps({"baseBranch": "develop"}))
        self.project = self.folder / "project"
        _git(self.folder, "clone", "-q", str(self.remote), str(self.project))

    def start(self, directory=None):
        event = {"hook_event_name": "SessionStart", "source": "startup", "cwd": str(directory or self.project)}
        completed = subprocess.run([sys.executable, str(_HOOK)], input=json.dumps(event), capture_output=True, text=True, timeout=60)
        self.assertEqual((0, ""), (completed.returncode, completed.stderr))
        return json.loads(completed.stdout) if completed.stdout.strip() else None

    def head(self, directory=None, ref="HEAD"):
        return _git(directory or self.project, "rev-parse", ref)

    def worktree(self, name):
        path = self.folder / name
        _git(self.project, "worktree", "add", "-q", "-b", name, str(path), "develop")
        return path

    def test_an_outdated_base_branch_is_fast_forwarded(self):
        new = _commit(self.remote, "new")

        output = self.start()

        self.assertEqual(new, self.head())
        self.assertTrue((self.project / "new").is_file())
        self.assertIn(new[:8], output["hookSpecificOutput"]["additionalContext"])
        self.assertNotIn("systemMessage", output)

    def test_a_current_base_branch_gives_no_output(self):
        self.assertIsNone(self.start())

    def test_uncommitted_changes_stay_and_are_reported(self):
        _commit(self.remote, "new")
        (self.project / ".agent-kit/config.json").write_text('{"baseBranch": "develop", "gates": []}')

        output = self.start()

        self.assertEqual(self.old, self.head())
        self.assertIn("gates", (self.project / ".agent-kit/config.json").read_text())
        self.assertIn("uncommitted changes", output["systemMessage"])

    def test_an_untracked_file_that_the_update_would_replace_stays(self):
        _commit(self.remote, "new", "remote")
        (self.project / "new").write_text("local")

        output = self.start()

        self.assertEqual(self.old, self.head())
        self.assertEqual("local", (self.project / "new").read_text())
        self.assertIn("refused", output["systemMessage"])

    def test_local_commits_on_the_base_branch_stay(self):
        local = _commit(self.project, "local")
        self.assertIsNone(self.start())

        _commit(self.remote, "new")
        output = self.start()

        self.assertEqual(local, self.head())
        self.assertIn("diverged", output["systemMessage"])

    def test_a_session_in_a_new_worktree_starts_from_the_updated_base_branch(self):
        path = self.worktree("task")
        new = _commit(self.remote, "new")

        self.start(path)

        self.assertEqual(new, self.head(path))
        self.assertEqual("task", _git(path, "symbolic-ref", "--short", "HEAD"))
        self.assertEqual(new, self.head())

    def test_a_branch_with_its_own_commits_stays(self):
        path = self.worktree("task")
        own = _commit(path, "own")
        new = _commit(self.remote, "new")

        self.start(path)

        self.assertEqual(own, self.head(path))
        self.assertEqual(new, self.head())

    def test_a_base_branch_that_no_worktree_has_is_updated(self):
        _git(self.project, "checkout", "-q", "-b", "task")
        own = _commit(self.project, "own")
        new = _commit(self.remote, "new")

        self.start()

        self.assertEqual(new, self.head(ref="develop"))
        self.assertEqual(own, self.head())

    def test_a_failed_fetch_is_reported(self):
        _git(self.project, "remote", "set-url", "origin", str(self.folder / "missing"))

        output = self.start()

        self.assertEqual(self.old, self.head())
        self.assertIn("fetch of develop", output["systemMessage"])

    def test_a_project_without_a_remote_gives_no_output(self):
        self.assertIsNone(self.start(self.remote))

    def test_a_folder_without_a_repository_gives_no_output(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertIsNone(self.start(directory))

    def test_the_settings_run_the_hook_at_the_start_of_a_session(self):
        groups = json.loads(_SETTINGS.read_text(encoding="utf-8"))["hooks"]["SessionStart"]

        self.assertEqual(["startup|clear"], [group["matcher"] for group in groups])
        self.assertIn(_HOOK.name, groups[0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
