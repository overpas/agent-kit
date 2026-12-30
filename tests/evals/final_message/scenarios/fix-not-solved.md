## Request

"The sync test fails about once in ten runs on the CI. Find out why and fix it."

## Log

- Created the worktree `.claude/worktrees/flaky-sync` and the branch `flaky-sync` from the base branch.
- Ran `test_sync_two_clients` 200 times: 19 failures, each with "expected 2 items, got 1".
- Found one cause: the test reads the list before the second client has confirmed its write. Changed the test to wait for the confirmation. Commit `e5f1c08`.
- Ran it 200 times again: 6 failures remain, with the same message.
- Found the second cause in the product code: `SyncServer.merge` reads the list and writes it back without a lock, so two writes at the same moment lose one item. This also happens to real users who edit a list on two devices at the same moment. It is data loss.
- Did not fix the second cause. There are two ways: a lock per list, which is a small change and makes writes to the same list wait for each other; or a version check with a retry in the client, which needs a change of the protocol and an update of the apps.
- Recommendation: the lock per list, because it stops the data loss now and needs no app update.
- Tried a longer timeout first. It made no difference, so removed it.
- Ran the tests with Python 3.12 and 3.13. The failure rate is the same.
- `test_sync_offline` prints a warning about an open socket. It is older than this work.
- Lint and types pass. The other 301 tests pass.
- The log format of the server made the search slow, because it has no milliseconds.
- Pushed the branch and opened the draft https://github.com/acme/notes/pull/203. The CI is red on `test_sync_two_clients` in one of three runs.
