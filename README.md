# agent-kit

A stack-agnostic agent setup for Claude Code: the feature factory, `/implement`, the
`feature-build` workflow, the review, demo and impact agents, the gate runner, the guideline guard
and the drift check. The kit holds only the process. Each project gives its stack details through
the ports in `.agent-kit/config.json`.

## Adopt

1. Copy the kit into the project root (an existing file asks before it is replaced):

   ```bash
   uvx copier copy --vcs-ref v0.1.2 https://github.com/overpas/agent-kit.git .
   ```

2. In Claude Code, in the project, type `/edit-guidelines /setup`. The setup skill fills the stubs
   (Copier keeps them on update), writes the verification gates, makes the lint strict, excludes
   `.claude/` from the linters, installs the pre-commit hook and commits. It asks only for the
   decisions. `/edit-guidelines` lets it write the protected stubs in that turn.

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
| Kit-owned | `.claude/agents/`, `.claude/skills/` (except the stub), `.claude/hooks/`, `.claude/workflows/`, `scripts/feature-factory`, `scripts/impact-analysis`, `scripts/setup`, `scripts/docs-lint.py`, `scripts/tests/` (kit tests), `.agent-kit/check.py`, `.agent-kit/hooks/`, `CLAUDE.md` | replaced |
| Stubs | `.agent-kit/config.json`, `.agent-kit/demo.md`, `.claude/skills/code-conventions/` | never touched |
| Shared | `AGENTS.md` (the kit block), `.claude/settings.json` (the kit values), `.gitignore` (the kit lines) | 3-way merge |
| Project-only | everything else, for example the port scripts | not touched |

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
- `docs`: `codeSuffixes` and `modulePattern` for `scripts/docs-lint.py`.
- `preCommit`: the commands that the pre-commit hook runs last.

`python3 scripts/feature-factory/gates.py catalog` prints the gates as the feature factory sees
them.

## Release

1. Change the template and run `python3 template/.agent-kit/check.py --write-manifest template`.
2. Run `python3 -m unittest discover -s tests` and, in a project, the kit tests in `scripts/tests/`.
3. Commit, tag `vX.Y.Z` and push the tag.
