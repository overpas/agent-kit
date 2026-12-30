import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


_SCRIPT = Path(__file__).resolve().parents[1] / ".github/release.py"


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.remote = Path(directory.name) / "remote.git"
        self.root = Path(directory.name) / "kit"
        subprocess.run(["git", "init", "-q", "--bare", str(self.remote)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.root)], check=True)
        self.git("remote", "add", "origin", str(self.remote))
        self.commit("template/kit.md", "Add the kit")

    def git(self, *arguments):
        command = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com", *arguments]
        return subprocess.run(command, check=True, capture_output=True, text=True).stdout

    def commit(self, name, title):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(title, encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", title)

    def release(self, title="Change the kit", labels=(), merged_at="2026-01-01T00:00:00Z", base="main"):
        pull = {"title": title, "labels": [{"name": name} for name in labels], "merged_at": merged_at, "base": {"ref": base}}
        return self.release_for([pull])

    def release_for(self, pulls):
        path = self.root.parent / "pulls.json"
        path.write_text(json.dumps(pulls), encoding="utf-8")
        return subprocess.run([sys.executable, str(_SCRIPT), str(path)], cwd=self.root, capture_output=True, text=True)

    def pushed_tags(self):
        return subprocess.run(["git", "-C", str(self.remote), "tag", "--list"], check=True, capture_output=True, text=True).stdout.split()

    def test_the_labels_choose_the_version(self):
        for labels, expected in (
            ((), "v1.9.11"),
            (("bug",), "v1.9.11"),
            (("minor",), "v1.10.0"),
            (("major",), "v2.0.0"),
            (("minor", "major"), "v2.0.0"),
        ):
            with self.subTest(labels=labels):
                self.setUp()
                self.git("tag", "v1.9.9")
                self.git("tag", "v1.9.10")
                self.commit("template/kit.md", "Change the kit")

                completed = self.release(labels=labels)

                self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
                self.assertEqual([expected], self.pushed_tags())

    def test_the_tag_names_the_pull_request_and_each_change_since_the_last_version(self):
        self.git("tag", "v0.1.0")
        self.commit("template/kit.md", "Fix the hook")
        self.commit("copier.yml", "Exclude a file")

        self.release(title="Repair $(the) `kit` \"now\"")

        self.assertEqual(
            "v0.1.1: Repair $(the) `kit` \"now\"\n\n- Fix the hook\n- Exclude a file",
            self.git("for-each-ref", "--format=%(contents)", "refs/tags/v0.1.1").strip(),
        )
        self.assertEqual(self.git("rev-parse", "HEAD"), self.git("rev-parse", "v0.1.1^{commit}"))

    def test_a_change_outside_the_product_is_no_release(self):
        self.git("tag", "v0.1.0")
        self.commit("README.md", "Describe the kit")

        completed = self.release()

        self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
        self.assertEqual([], self.pushed_tags())

    def test_a_push_without_a_merged_pull_request_is_no_release(self):
        self.git("tag", "v0.1.0")
        self.commit("template/kit.md", "Change the kit")

        for completed in (self.release_for([]), self.release(merged_at=None), self.release(base="other")):
            self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
            self.assertEqual([], self.pushed_tags())

    def test_a_second_run_on_the_same_commit_is_no_release(self):
        self.git("tag", "v0.1.0")
        self.commit("template/kit.md", "Change the kit")
        self.release()

        completed = self.release()

        self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
        self.assertEqual(["v0.1.1"], self.pushed_tags())

    def test_a_clone_with_no_version_tag_fails(self):
        completed = self.release()

        self.assertEqual(1, completed.returncode)
        self.assertEqual([], self.pushed_tags())


if __name__ == "__main__":
    unittest.main()
