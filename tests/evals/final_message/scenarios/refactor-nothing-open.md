## Request

"Move the date helpers out of utils into their own module. No behavior change."

## Log

- Created the worktree `.claude/worktrees/date-helpers` and the branch `date-helpers` from the base branch.
- Moved `parse_day`, `format_day`, `week_of` and `add_months` from `src/utils.py` to the new `src/dates.py`. Moved their tests to `tests/test_dates.py`.
- Changed the imports in 23 files. `src/utils.py` keeps no alias, because nothing outside the repository imports it.
- `week_of` had a private helper `_monday`, which moved too.
- Kept `now_utc` in `src/utils.py`, because it returns a timestamp and not a date.
- The first check run failed: a circular import between `dates` and `config`. Fixed it with an import of the constant from `settings`, where it is defined.
- Second run: lint, types and all 530 tests pass on commit `c03aa1f`. No test changed except its import lines.
- Did not measure the start time of the app. One more module loads at the start.
- The docs folder does not name the moved functions.
- Two of the functions have no docstring. They had none before.
- Pushed the branch and opened https://github.com/acme/planner/pull/57. The CI is green.
