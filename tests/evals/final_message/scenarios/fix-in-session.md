## Request

"The export drops the last row when the file has more than 1000 rows. Fix it."

## Log

- Created the worktree `.claude/worktrees/export-last-row` and the branch `export-last-row` from the base branch.
- Reproduced the bug with a file of 1001 rows: the export has 1000 rows.
- Cause: `write_batches` in `src/export/writer.py` writes a batch only when it is full, so the rest after the last full batch is never written. A file with an exact multiple of 1000 rows is not affected.
- Fix: `write_batches` now writes the remaining rows after the loop. Changed `src/export/writer.py` and `tests/test_writer.py`.
- Renamed the local variable `buf` to `batch` in the same function.
- Added three tests: 999, 1000 and 1001 rows. The 1001 test failed before the fix and passes now.
- First run of the checks: the lint failed on an unused import in the new test. Removed it.
- Second run: `test_retry_backoff` failed once. It passed in the next run and does not touch the export. It also failed once on the base branch last week.
- Third run: lint, types and all 214 tests pass on commit `4be1a90`.
- Ran the export on a sample of 2500 rows by hand: all 2500 rows are in the output.
- Did not run the export on Windows. The code has no platform-specific part.
- Noticed that the comment header of `writer.py` still names the old company. Did not change it.
- Files that users exported before the fix still miss their last rows. The export history table shows 37 exports with more than 1000 rows since the bug came in with version 2.3. The app has no function that exports them again or tells their owners.
- Pushed the branch and opened https://github.com/acme/ledger/pull/412. The CI is green.
