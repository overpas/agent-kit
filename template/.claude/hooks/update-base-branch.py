#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


CONFIG = ".agent-kit/config.json"
FETCH_TIMEOUT = 15
QUIET = {"GIT_TERMINAL_PROMPT": "0", "SSH_ASKPASS_REQUIRE": "never"}


def git(directory, *arguments):
    completed = subprocess.run(["git", "-C", str(directory), *arguments], stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return completed.stdout.strip() if completed.returncode == 0 else None


def fetch(directory, remote, ref):
    try:
        completed = subprocess.run(
            ["git", "-C", str(directory), "fetch", "--quiet", remote, ref],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={**os.environ, **QUIET},
            timeout=FETCH_TIMEOUT,
            start_new_session=True,
        )
    except subprocess.TimeoutExpired:
        return False
    return completed.returncode == 0


def base_branch(root):
    try:
        name = json.loads((root / CONFIG).read_text(encoding="utf-8")).get("baseBranch")
    except (OSError, ValueError, AttributeError):
        name = None
    return name if isinstance(name, str) and name else "main"


def checkout_of(root, branch):
    path = None
    for line in (git(root, "worktree", "list", "--porcelain") or "").splitlines():
        if line.startswith("worktree "):
            path = line.removeprefix("worktree ")
        elif line == f"branch refs/heads/{branch}":
            return path
    return None


def is_ancestor(root, older, newer):
    return git(root, "merge-base", "--is-ancestor", older, newer) is not None


def fast_forward(directory, target):
    if git(directory, "status", "--porcelain", "--untracked-files=no") != "":
        return "it has uncommitted changes"
    if git(directory, "merge", "--ff-only", "--quiet", target) is None:
        return "git refused the fast-forward"
    return None


def update_base(root, base, upstream, target):
    checkout = checkout_of(root, base)
    if checkout:
        problem = fast_forward(checkout, target)
        return f"{problem} in {checkout}" if problem else None
    if git(root, "fetch", "--quiet", ".", f"{upstream}:refs/heads/{base}") is None:
        return "git refused the fast-forward"
    return None


def update(root):
    base = base_branch(root)
    before = git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{base}")
    remote = git(root, "config", f"branch.{base}.remote")
    ref = git(root, "config", f"branch.{base}.merge")
    upstream = git(root, "for-each-ref", "--format=%(upstream)", f"refs/heads/{base}")
    if not (before and remote and ref and upstream):
        return [], []
    done, problems = [], []
    if not fetch(root, remote, ref):
        problems.append(f"The fetch of {base} from {remote} failed, so {base} can be outdated.")
    target = git(root, "rev-parse", "--verify", "--quiet", upstream)
    if target is None or is_ancestor(root, target, before):
        return done, problems
    if not is_ancestor(root, before, target):
        return done, [*problems, f"{base} and its upstream have diverged, so {base} was not updated."]
    branch = git(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    untouched = branch not in (None, base) and git(root, "rev-parse", "HEAD") == before
    problem = update_base(root, base, upstream, target)
    if problem:
        problems.append(f"{base} is behind its upstream and was not updated: {problem}.")
    else:
        done.append(f"{base} was fast-forwarded from {before[:8]} to {target[:8]}.")
    if untouched:
        problem = fast_forward(root, target)
        if problem:
            problems.append(f"{branch} starts from an outdated {base} and was not updated: {problem}.")
        else:
            done.append(f"{branch} had no commits of its own and was fast-forwarded to {target[:8]} too.")
    return done, problems


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    top = git(event.get("cwd") or ".", "rev-parse", "--show-toplevel") if isinstance(event, dict) else None
    if not top:
        return 0
    done, problems = update(Path(top))
    if done or problems:
        output = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": " ".join(done + problems)}}
        if problems:
            output["systemMessage"] = " ".join(problems)
        print(json.dumps(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
