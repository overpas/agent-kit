import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest


_KIT = Path(__file__).resolve().parents[1]
_TEMPLATE = _KIT / "template"
_SPEC = importlib.util.spec_from_file_location("check", _TEMPLATE / ".agent-kit/check.py")
check = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check)

_VERSIONING_SPEC = importlib.util.spec_from_file_location("versioning", _TEMPLATE / "scripts/versioning/versioning.py")
versioning = importlib.util.module_from_spec(_VERSIONING_SPEC)
sys.modules["versioning"] = versioning
_VERSIONING_SPEC.loader.exec_module(versioning)

_GITHUB = _TEMPLATE / ".claude/skills/setup/references/github"
_SQUASH_WIDTH = 72

_STACK = re.compile(
    r"gradle|kotlin|android|\bios\b|detekt|swift|xcode|emulator|simulator|kover|allure|gitleaks|mauth|\.kt\b|\badb\b|simctl|ffmpeg|\bavd\b",
    re.IGNORECASE,
)

_BRANCH_MAIN = re.compile(r"\bmain\b(?! checkout| worktree| user journeys|-thread)")


def _skip_if_exists():
    lines = (_KIT / "copier.yml").read_text(encoding="utf-8").splitlines()
    start = lines.index("_skip_if_exists:") + 1
    entries = []
    for line in lines[start:]:
        if not line.startswith("  - "):
            break
        entries.append(line[4:].strip())
    return entries


class KitTest(unittest.TestCase):
    def test_manifest_matches_the_template(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "template"
            shutil.copytree(_TEMPLATE, copy, symlinks=True)
            check.main(["--write-manifest", str(copy)])

            self.assertEqual(
                json.loads((copy / check.MANIFEST).read_text(encoding="utf-8")),
                json.loads((_TEMPLATE / check.MANIFEST).read_text(encoding="utf-8")),
                "run python3 template/.agent-kit/check.py --write-manifest template",
            )

    def test_stubs_are_the_files_that_copier_never_overwrites(self):
        self.assertEqual(sorted(check.STUBS), sorted(_skip_if_exists()))

    def test_template_has_no_stack_words(self):
        found = []
        for path in sorted(_TEMPLATE.rglob("*")):
            if path.is_file() and not path.is_symlink() and "__pycache__" not in path.parts:
                for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if _STACK.search(line):
                        found.append(f"{path.relative_to(_TEMPLATE)}:{number}: {line.strip()}")
        self.assertEqual([], found)

    def test_template_text_takes_the_base_branch_from_the_config(self):
        found = []
        for path in sorted(_TEMPLATE.rglob("*.md")):
            if not path.is_symlink():
                for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                    if _BRANCH_MAIN.search(line) and "`baseBranch`" not in line:
                        found.append(f"{path.relative_to(_TEMPLATE)}:{number}: {line.strip()}")
        self.assertEqual([], found)

    def test_workflows_give_the_text_of_a_user_to_a_step_only_through_env(self):
        names = []
        for path in [*sorted(_GITHUB.glob("*.yml")), *sorted((_KIT / ".github/workflows").glob("*.yml"))]:
            names.append(path.name)
            inside = None
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                indent = len(line) - len(line.lstrip())
                if inside is not None and line.strip() and indent <= inside:
                    inside = None
                if line.strip().removeprefix("- ").startswith("run:"):
                    inside = indent
                if inside is not None:
                    self.assertNotIn("${{", line, f"{path.name}:{number}")
        self.assertEqual(["pr-title.yml", "release.yml", "release.yml"], names)

    def test_each_commit_type_has_an_issue_and_a_pull_request_template(self):
        for folder in ("ISSUE_TEMPLATE", "PULL_REQUEST_TEMPLATE"):
            names = [path.stem for path in (_GITHUB / folder).glob("*.md")]
            self.assertEqual(sorted(versioning.TYPES), sorted(names), folder)
        for name in versioning.TYPES:
            text = (_GITHUB / f"ISSUE_TEMPLATE/{name}.md").read_text(encoding="utf-8")
            self.assertIn(f'\ntitle: "{name}: "\n', text)

    def test_only_the_types_of_a_build_with_an_impact_report_have_an_impact_section(self):
        found = [path.stem for path in sorted(_GITHUB.rglob("*.md")) if "\n## Impact\n" in path.read_text(encoding="utf-8")]
        self.assertEqual(["feat", "fix", "refactor"], found)

    def test_an_unfilled_pull_request_template_does_not_change_the_release(self):
        for path in [_GITHUB / "pull_request_template.md", *sorted((_GITHUB / "PULL_REQUEST_TEMPLATE").glob("*.md"))]:
            text = path.read_text(encoding="utf-8")
            wrapped = "\n".join(textwrap.fill(line, _SQUASH_WIDTH) for line in text.splitlines())
            for body in (text, wrapped):
                self.assertIsNone(versioning.breaking_text(body), path.name)
                self.assertEqual([], versioning.REVERTED_COMMIT.findall(body), path.name)
                self.assertEqual([], versioning.REVERTED_PULL_REQUEST.findall(body), path.name)
            self.assertNotRegex(text, r"(?<!`)BREAKING[ -]CHANGE", path.name)

    @unittest.skipUnless(shutil.which("uvx"), "uvx is missing")
    def test_a_new_project_has_no_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            kit = Path(directory) / "kit"
            shutil.copytree(_KIT, kit, symlinks=True, ignore=shutil.ignore_patterns(".git", "__pycache__"))
            for command in (["init", "-q", "-b", "main"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "kit"]):
                subprocess.run(["git", "-C", str(kit), *command], check=True, capture_output=True)
            project = Path(directory) / "project"
            subprocess.run(["uvx", "copier", "copy", "--defaults", "--quiet", "--vcs-ref", "HEAD", str(kit), str(project)], check=True, capture_output=True)

            completed = subprocess.run(["python3", str(project / ".agent-kit/check.py")], capture_output=True, text=True)

            self.assertEqual((0, ""), (completed.returncode, completed.stdout))


if __name__ == "__main__":
    unittest.main()
