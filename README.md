# agent-kit

A stack-agnostic agent setup for Claude Code: the feature factory, a skill for each kind of task,
the `build` workflow, the review, demo and impact agents, the gate runner, releases from
Conventional Commits, the guideline guard and the drift check. The kit holds only the process. Each project gives its stack details through
the ports in `.agent-kit/config.json`.

## Adopt

1. Copy the kit into the project root (an existing file asks before it is replaced):

   ```bash
   uvx copier copy --vcs-ref v0.3.0 https://github.com/overpas/agent-kit.git .
   ```

2. In Claude Code, in the project, type `/edit-guidelines /setup`. The setup skill fills the stubs
   (Copier keeps them on update), writes the verification gates, makes the lint strict, excludes
   `.claude/` from the linters, installs the pre-commit hook and commits. It asks only for the
   decisions. `/edit-guidelines` lets it write the protected stubs in that turn.

## Skills

You start each task with the skill of its kind. The skill sets the commit type and says what proves
that the task is done.

| Skill | For | You approve a plan | How it runs |
|---|---|---|---|
| `/feature-factory` | a new feature with a spec | when you take part in the planning | full build |
| `/implement` | a small feature | yes | full build |
| `/fix` | a bug, from its proven cause | no | full build |
| `/refactor` | a better structure with the same behavior | yes | full build |
| `/perf` | a measured gain in time or memory | yes | light build |
| `/test` | missing or flaky tests | no | light build |
| `/docs` | documentation | no | in the session, with a review loop |
| `/chore` | dependencies, build scripts, CI, tool settings | no | in the session |
| `/revert` | the removal of a merged change | no | in the session |

Each task ends with the `pull-request` skill when the repository has a remote. It fills the pull
request template of the commit type, and adds the impact summary when the build made an impact report.
You can also call `/pull-request` for a branch that no task skill made.

A full build has the coder, the gates, both reviewers, the demo and the impact report. A light build
has the coder, the gates and the code reviewer.

## Commits and releases

`/setup` recommends Conventional Commits with squash merge, and each project can say no. With them:

- The `commit-msg` hook checks each local commit, and the "PR title" workflow checks the title that
  becomes the message on the base branch.
- On GitHub, `/setup` also adds an issue template and a pull request template for each commit type, and
  a short default pull request template for the browser, where GitHub has no choice of template. They
  belong to the project, so an update of the kit does not change them.
- `feat` gives a minor version, `fix` and `perf` give a patch version, and a breaking change gives a
  major version, or a minor version before 1.0.
- **On GitHub:** open Actions, select "Release" and press "Run workflow". "Dry run" shows the version
  and the notes and publishes nothing. "Test build" publishes a prerelease, which never counts for
  the next stable version. The run stops when CI is not green on the commit.
- **Without GitHub:** on a clean base branch, run
  `python3 scripts/versioning/versioning.py tag --dry-run`, then the same command without
  `--dry-run`. It writes `CHANGELOG.md`, commits and tags. It never pushes.

A project that adopted the kit before this can run `/edit-guidelines /setup` again: the scan shows
the open decision and the missing templates. Until then nothing changes for it.

## Update

```bash
uvx copier update -a .agent-kit/answers.yml --vcs-ref <tag>
```

Copier replaces the kit-owned files, keeps the stubs and merges `AGENTS.md`, `.gitignore` and
`.claude/settings.json` (a conflict shows as inline markers). `.agent-kit/answers.yml` records the
version.

## File groups

| Group | Files | On update |
|---|---|---|
| Kit-owned | `.claude/agents/`, `.claude/skills/` (except the stub), `.claude/hooks/`, `.claude/workflows/`, `scripts/feature-factory`, `scripts/impact-analysis`, `scripts/setup`, `scripts/versioning`, `scripts/docs-lint.py`, `scripts/tests/` (kit tests), `.agent-kit/check.py`, `.agent-kit/hooks/`, `CLAUDE.md` | replaced |
| Stubs | `.agent-kit/config.json`, `.agent-kit/demo.md`, `.claude/skills/code-conventions/` | never touched |
| Shared | `AGENTS.md` (the kit block), `.claude/settings.json` (the kit values), `.gitignore` (the kit lines) | 3-way merge |
| Project-only | everything else, for example the port scripts and `.github/` | not touched |

## Drift check

`.agent-kit/check.py` compares the kit-owned files, the kit block of `AGENTS.md`, the kit values of
`.claude/settings.json` and the kit lines of `.gitignore` with `.agent-kit/manifest.json`. The
pre-commit hook and the integrity gate run it. A fix to a kit-owned file goes to this repository,
in a new version, and then to each project with `copier update`.

## Ports

All ports are in `.agent-kit/config.json`. A command is a list of arguments; a first argument with
a `/` is relative to the project root. A port fails with a non-zero exit code, and its stdout lines
are the problems.

- `baseBranch`: the branch that new work starts from and merges into, `main` when absent. The Git
  rules of `AGENTS.md`, the feature factory and the merge and impact skills use it.
- `gates`: the verification gates, in run order. Each has `id`, `command`, `level`, `when`, and
  optionally `timeout` (seconds), `needs` (gate ids that must pass first), `preflight` (a command
  that prints the missing tools), `device`, `retries`, `envError` (a regex of the output that makes
  a failure an environment error) and `excerpt` (`start`, `stop`, `skip`, `pick` regexes and `last`,
  the lines of the log excerpt). `integrity` is built in and runs first.
- `uiGates`: the gates that a UI change makes mandatory.
- `integrity`: `protected` (globs that the build may not change), `coderProtected` (globs that the
  coder may not write), `codeSuffixes`, `forbiddenLine`, `testPath`, `baseline` and `keyFile`
  (regexes), `preflight` and `secretScan` (a command with `--base <sha>` or `--staged` that prints
  one line per secret).
- `devices`: a command per device with the subcommands `preflight`, `up` (prints `KEY=VALUE` lines
  for the environment of the gate), `alive`, `release` and `clear`, and optional `upTimeout`,
  `releaseTimeout` and `clearTimeout`. One lock in the git common directory covers all device work.
- `demo.platforms`: per platform a `capture` command (`--test --out --label --root`, prints JSON
  with `testExitCode`, `video`, `stills` and `captions`, or `{"status": "env-error"}` with exit 3),
  and optional `device`, `preflight` and `timeout`.
- `impact`: `scoring` (importance levels, kinds, thresholds), `paths` (`security`, `areas`,
  `userFacing`, `test`, `moduleMarkers` (file name globs: each folder with a match is a module),
  `moduleFolders` (folder globs, one per path segment: each folder that matches is a module),
  `moduleExclude`; without module rules the report shows modules as not defined) and
  `dependencies` (a command with `--base --head` that prints the dependency list as JSON).
  `scripts/impact-analysis/impact.py modules` prints the modules of the rules.
- `commits`: `conventional`, true or false. The `commit-msg` hook, the Git rules of `AGENTS.md` and the
  merge skill use it. When it is absent, the format is off and the setup scan reports it.
- `release`: `changelog` (`github`, the notes of the GitHub release, or `file`, a `CHANGELOG.md`) and
  the optional `prepare`, a command that gets the version as its last argument and writes it into the
  version files of the project.
- `docs`: `codeSuffixes` and `modulePattern` for `scripts/docs-lint.py`.
- `preCommit`: the commands that the pre-commit hook runs last.

`python3 scripts/feature-factory/gates.py catalog` prints the gates as the feature factory sees
them.

## Release

1. Change the template and run `python3 template/.agent-kit/check.py --write-manifest template`.
2. Run `python3 -m unittest discover -s tests` and, in a project, the kit tests in `scripts/tests/`.
3. For a new feature, put the label `minor` on the pull request before the merge, and for a breaking
   change the label `major`. Without a label, the patch version goes up.
4. Merge the pull request. The "Release" workflow runs the tests, tags `main` and pushes the tag. A
   merge that leaves `template/` and `copier.yml` as in the last version makes no release, because
   projects would get nothing new.

When the workflow fails, no tag is pushed. Repair the cause in a new pull request, or rerun the
workflow when the cause was not in the kit: the next successful run releases all changes since the
last version.
