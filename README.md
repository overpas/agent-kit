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

2. Fill in the stubs. Copier never overwrites them:
   - `.agent-kit/config.json`: the ports (see below).
   - `.agent-kit/demo.md`: the test name format of each demo platform, the platform order, the
     device limits and the files that a "before" worktree needs.
   - `.claude/skills/code-conventions/`: the code, test and architecture rules of the project.
   - The part of `AGENTS.md` after `<!-- agent-kit:end -->`: the project rules, the setup and the
     Verification section with its levels and commands.
3. Exclude `.claude/` from the linters of the project: `.claude/workflows/feature-build.js` is a
   workflow script with a top-level `return`, not a module.
4. Install the pre-commit hook: `git config core.hooksPath .agent-kit/hooks`, or call
   `.agent-kit/hooks/pre-commit` from the hook that the project has.
5. Commit. `python3 .agent-kit/check.py` must print nothing.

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
| Kit-owned | `.claude/agents/`, `.claude/skills/` (except the stub), `.claude/hooks/`, `.claude/workflows/`, `scripts/feature-factory`, `scripts/impact-analysis`, `scripts/docs-lint.py`, `scripts/tests/` (kit tests), `.agent-kit/check.py`, `.agent-kit/hooks/`, `CLAUDE.md` | replaced |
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
  `userFacing`, `test`, `moduleMarkers`, `moduleExclude`) and `dependencies` (a command with
  `--base --head` that prints the dependency list as JSON).
- `docs`: `codeSuffixes` and `modulePattern` for `scripts/docs-lint.py`.
- `preCommit`: the commands that the pre-commit hook runs last.

`python3 scripts/feature-factory/gates.py catalog` prints the gates as the feature factory sees
them.

## Release

1. Change the template and run `python3 template/.agent-kit/check.py --write-manifest template`.
2. Run `python3 -m unittest discover -s tests` and, in a project, the kit tests in `scripts/tests/`.
3. Commit, tag `vX.Y.Z` and push the tag.
