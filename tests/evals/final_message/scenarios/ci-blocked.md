## Request

"Make the CI publish the package when I push a version tag."

## Log

- Created the worktree `.claude/worktrees/publish-on-tag` and the branch `publish-on-tag` from the base branch.
- Added `.github/workflows/publish.yml`: a push of a tag `v*` builds the package, runs the tests and uploads the package to the registry.
- The workflow uses trusted publishing, so the repository stores no token. The jobs have only the permissions `contents: read` and `id-token: write`.
- Pinned each action to a commit hash, as in the other workflows. Set `timeout-minutes: 15`.
- A tag that does not match the version in `pyproject.toml` stops the job before the upload.
- `actionlint` found a missing quote in the first version. Fixed it.
- Local checks: lint and all 96 tests pass on commit `7d20b5e`.
- Tried the workflow on the pull request with a dry run: the build and the tests pass. The upload step fails with "invalid-publisher: no matching trusted publisher". The registry does not know this repository yet. Only the owner of the package can add it: on the registry page of the package, Settings, Publishing, add the repository `acme/slugger` with the workflow `publish.yml`.
- Until then each version tag gives a failed job and no published package.
- The dry run took 3 minutes. A cache for the dependencies could save about 40 seconds. Did not add it.
- The runner printed a deprecation notice for Node 20 in the checkout action. It has no effect now.
- The README still describes the manual upload in one sentence. Changed it to name the tag.
- Pushed the branch and opened https://github.com/acme/slugger/pull/19. The dry run is red because of the upload step, and the other checks are green.
