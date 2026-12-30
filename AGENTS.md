# AGENTS.md

## General

### Do

- Start each reply with the result and what the user must decide or do. Always include a failure that
  is still open and a key behavior that is not verified, because the user relies on the result.
- Keep the last message of a task to what changes the next step of the user, because the user reads
  it to decide: the result with its link, each decision or action, and each open risk with its
  effect. Most often this takes less than 100 words of plain sentences. Leave out how the change
  works, the steps, passed checks, fixed problems, minor findings and small gaps, and do not mention
  that you left them out. What a reviewer needs of them goes to the pull request.
- Format replies in plain Markdown with no HTML tags, because some clients show the tags as text.
- Always start work in a new git branch from `main`, unless the user names another base branch.
  Obey "Git".
- Don't leave any files unstaged and uncommitted. Either stage and commit or add to `.gitignore` if
  it makes sense.

### Don't

- Write any comments in the code. This rule overrides the comment rules of plugin skills.

## Docs

Applies to every markdown file in the repo that agents read: this file, the README and each
guideline, skill, agent, hook and workflow text and template under `template/`. The template text
becomes the guidelines of each project, so it obeys the same rules. Memory follows the same writing
rules, but it may keep names, versions and dated facts when they are the lesson.

- Write each claim as an invariant, as current state or as an assumption. An invariant says what
  must stay true, why, and its source: a user decision, an external constraint or a dated
  measurement; a reason that no record supports is marked "Why (inferred):". Current state is left
  to the code: specs, designs, decisions and investigations name code only in general terms, except
  the check in "Enforced by", and a guideline may name the code that its rule requires. An
  assumption binds nothing until the user confirms it.
- Before each sentence, ask: if the code changed this detail and each test and each behavior that
  the user sees stayed the same, would the doc be wrong? If yes, delete the sentence.
- A rule states its purpose first, then the means, and its scope or exit condition when it is not
  permanent. The case that caused it is an example, not the scope; session history, quotes and
  dates go to the commit message.
- When reading, rank the user's current words first, then recorded user decisions and the checks
  that enforce them, then code, then invariants with a reason; the rest is a hint, never a
  requirement. A doc that describes existing code and disagrees with it is wrong, so flag the
  mismatch and do not change the code to match the description.
- Apply a rule by its purpose. When the letter and the purpose disagree, ask; an agent that cannot
  ask follows the letter and reports the conflict in its result. Where no rule applies, decide.
- When an invariant matters, enforce it in a test, a type, a lint rule or a hook, and name that
  check in the doc. Unenforced prose is softer and reads as such.
- Cite another doc; do not copy its text, because copies drift and gain authority.
- Create or expand a doc only when the user asks for it; memory follows its own rules. Prefer
  deleting a stale sentence to adding one.
- A lesson from one session goes to memory first, with the purpose first and the case as an
  example. It becomes a guideline only when it recurs and the user confirms the distilled text;
  merge it into a rule with the same purpose where one exists.
- `python3 template/scripts/docs-lint.py <file>...` flags candidates: code names, counts, versions,
  "currently", transcript residue and rules with no reason; treat each one as a question. Its
  reference checks (a missing "Enforced by" test, a source that is not permitted, a broken link)
  are exact: fix each one.

## Git

- Work only in a linked worktree under `.claude/worktrees/`, never in the main checkout. Parallel
  sessions in one checkout break each other's branches and uncommitted changes.
- If the session is in the main checkout, call `EnterWorktree` first. If it is already in a
  worktree, stay there and do not create a nested worktree.
- In the worktree, create a new branch from `main` (or the base branch that the user names):
  `git checkout -b <branch> main`.
- One branch per session, unless the user deviates from initial topic - in this case ask the user if
  you should continue working in the same branch or create a new one.
- At the end commit all the work. Keep the branch and report its name. Do not merge it, tag it or
  push a tag unless the user asks, because a pushed tag is a release that projects can install.
- Fixes, corrections, improvements belong in the same branch.
- If the repo has remotes, create a PR when done.

## Kit repository

- `template/` is the product: Copier copies it into each project. The root files (this file,
  CLAUDE.md, the README, `copier.yml` and `tests/`) stay in this repository.
- The template holds only the process and no stack details, so that one kit serves each stack.
  Each project gives its stack through the ports and the stubs. Enforced by: `tests/test_kit.py`,
  which rejects stack words in the template.
- After each change under `template/`, run
  `python3 template/.agent-kit/check.py --write-manifest template`, because the drift check of each
  project compares its kit-owned files with this manifest. Enforced by: `tests/test_kit.py`.
- The stubs in `template/.agent-kit/check.py` and `_skip_if_exists` in `copier.yml` list the same
  files, so that the drift check skips exactly the files that Copier never overwrites. Enforced by:
  `tests/test_kit.py`.
- In `template/AGENTS.md`, kit rules go between `<!-- agent-kit:begin -->` and
  `<!-- agent-kit:end -->`, and the text after the block is the stub that each project fills in.
  The drift check compares only the block, so a project keeps its own part.
  `template/CLAUDE.md` stays a symlink to `template/AGENTS.md`.
- A release follows the "Release" section of the README.

## Guideline files

- Change this file and CLAUDE.md only when the user asks. When a change sets a convention, propose
  the text in chat first.
- The files under `template/` are the source of the kit: change them as the task needs. The guard
  hook in the template protects them only in a project.
- Do not change a guideline to fit the task. When the code breaks a guideline, fix the code or ask
  the user.

## Setup

- Python 3.
- uv, for `uvx copier` and for the test that copies the kit into a new project. Without `uvx`, that
  test is skipped.

## Verification

### L1: Kit tests

`python3 -m unittest discover -s tests`. Run it after each change.

### L2: Template script tests

`cd template && python3 -m unittest discover -s scripts/tests`. Run it when `template/scripts/`,
`template/.claude/hooks/`, `template/.claude/workflows/` or `template/.agent-kit/` change.

### L3: Docs lint

`python3 template/scripts/docs-lint.py <file>...` on each changed markdown file. Obey "Docs" for
its findings.

### L4: Agent evals

Agents read the skill text, and no unit test shows how they read it. So, when a change under
`template/.claude/skills/` touches the behavior that an eval in `tests/evals/` checks, run that eval
with the commit before the change as the baseline:
`python3 tests/evals/<eval>/run.py --baseline <commit>`. Each run starts paid `claude -p`
sessions, so L1 does not run it.
