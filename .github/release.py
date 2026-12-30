#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import sys


KIT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KIT / "template/scripts/versioning"))
import versioning


BRANCH = "main"
PRODUCT = ("template", "copier.yml")
AUTHOR = ("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com")


def merged_pull_request(pulls: list[dict]) -> dict | None:
    return next((pull for pull in pulls if pull["merged_at"] and pull["base"]["ref"] == BRANCH), None)


def next_version(base: versioning.Version, labels: list[str]) -> versioning.Version:
    major, minor, patch = base
    if "major" in labels:
        return major + 1, 0, 0
    if "minor" in labels:
        return major, minor + 1, 0
    return major, minor, patch + 1


def release(root: Path, title: str, labels: list[str]) -> str | None:
    last, base = versioning.last_stable(versioning.git(root, "tag", "--list").split())
    if last is None:
        raise versioning.Error("There is no version tag to count from.")
    if not versioning.git(root, "diff", "--name-only", last, "HEAD", "--", *PRODUCT).strip():
        return None
    tag = f"v{versioning.format_version(next_version(base, labels))}"
    changes = versioning.git(root, "log", "--no-merges", "--reverse", "--format=- %s", f"{last}..HEAD")
    message = f"{tag}: {title}\n\n{changes}"
    versioning.git(root, *AUTHOR, "tag", "--annotate", "--cleanup=whitespace", "--file=-", tag, text=message)
    versioning.git(root, "push", "origin", f"refs/tags/{tag}")
    return tag


def main(path: str) -> int:
    pull = merged_pull_request(json.loads(Path(path).read_text(encoding="utf-8")))
    if pull is None:
        versioning.report("notice", "No release: the push is not the merge of a pull request.")
        return 0
    try:
        tag = release(Path.cwd(), pull["title"], [label["name"] for label in pull["labels"]])
    except versioning.Error as error:
        versioning.report("error", str(error))
        return 1
    versioning.report("notice", f"Released {tag}." if tag else "No release: the kit is the same as in the last version.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
