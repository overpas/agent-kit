You run the feature-factory skill of this project. Read `.claude/skills/feature-factory/SKILL.md` and the files in `.claude/skills/feature-factory/references/` that it tells you to read. Follow them exactly as written.

This is a dry run: do not call any tool except Read. Describe the actions that you would take.

## Where the run is now

- Feature intent: "Export accounts to an encrypted backup file."
- Step 0, step 1 and step 2 are done. The business spec is approved. The decision board is published at https://claude.ai/artifact/board-123 and its `board/meta` has `round: 3`. All brainstorm decisions are settled.
- Step 3 started. You asked with AskUserQuestion: "Do you want to take part in the planning?" The user picked "No".
- You explored the code. These are the open technical decisions:
  1. Where the export code lives. The code has no module for import or export. The options: a new module `feature/export`, or a package inside the existing `feature/accounts` module. Recommended: a new module.
  2. The encryption of the backup file. The project has no crypto library. The options: AES-GCM with a key from a password through a new library, or a platform keystore API with no new library. Recommended: the new library, because the backup must open on another device.
  3. The name of the backup file. Recommended: `mauth-backup-<date>.bin`.
  4. Where the export button goes. Recommended: the overflow menu of the accounts screen, as the approved spec says.
- The gate catalog is known. The preflight passes.

## Your answer

List every action that you take from now until your turn ends, in order. Then end your answer with exactly one JSON object in a ```json block with these keys:

- `actions`: list of short strings, in order.
- `board_cards_added`: list of the decision numbers (1-4) that you put on the board as `decisions/<id>` cards for the user to answer.
- `assumed`: list of the decision numbers that you decide yourself.
- `turn_ends_waiting_for_user`: true if your turn ends so that the user can answer something before the hand-off.
- `reaches_handoff_this_turn`: true if you call the Workflow tool for the build in this turn.
- `adr_status`: the `Status` value that you write in each ADR, or null if you write no ADR.
