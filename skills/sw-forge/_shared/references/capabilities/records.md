# Records capability

Creates and changes questions, decisions, reservations, splits and registry rows through one
script. Every write is validated, logged, owned and undoable. Do not hand-write these records.

## Usage

Run `_shared/scripts/record.py` with `--as <your skill>`. Add `--dry-run` first to see the plan; it
writes nothing. Exit 0 done, 2 invalid, 3 a human must supply something (for example approvers:
`workspace.py approvers add`), 4 you do not own that registry column.

| Need | Command |
| --- | --- |
| Record a question that stays open or waits for someone (one answered in the conversation is a `## Decisions` row instead) | `q new --title ... --affects FEAT-001 --owner PO --raised-from SRC-0001:L12-L14 --quote "..." --option "..." --option "..." --default B --default-why "..."` (the console's answer form shows the options and marks the suggested one; a source conflict gets no `--default`) |
| Record a question only a developer can settle | `q new --stage dev --why "..." --title ... --affects FEAT-001 --owner Dev`; move one with `q stage Q-001 --to dev --reason ...` |
| Answer it and record the decision | `q answer Q-001 --answer ... --no-change FEAT-001 --decided-by-role PO --decided-by-name ... --evidence-kind url --evidence-ref https://...` (every affected feature needs `--no-change` or `--amend`) |
| Withdraw it (the ID and file stay) | `q withdraw Q-001 --reason ...` |
| Record a decision | `dec new --title ... --affects FEAT-001 --decided-by-role ... --evidence-kind ... --evidence-ref ...` |
| Reserve features with their legacy names | `reserve feat --item "Title\|LEG-100,alias"` |
| Reserve the features of a group and record the split | `accept-split --group "name" [--goal "one line"] --item "Title\|alias" ...evidence flags...` |
| Move a feature to another group | `regroup FEAT-NNN --group "name"` |
| Reserve the project foundation as FEAT-000 | `accept-split --foundation [--bo BO-001] ...evidence flags...` (group `foundation`) |
| Track a wording change an answer implies | `q answer ... --amend "FEAT-001\|\|current wording\|\|proposed wording"` or `amend new --feat FEAT-001 --quote ... --proposed ...` |
| Close it once the draft carries the change | `amend apply AMD-001` (refused while the old wording remains); `amend reject AMD-001 --reason ...` |
| Set a registry cell you own | `register FEAT-001 --set "Title=..." --as sw-craft` |

## Rules

- A question lists the items it blocks in `affects`, a named owner and the cited lines. The program
  checks the citation and its quote against the saved snapshot and copies them.
- Under `signoff: required` a decision needs the decider's role and name from the manifest
  approvers, an evidence kind (`url`, `ticket`, `document`, `meeting`; `chat` only when the
  manifest allows it) and an evidence reference. An accepted split needs url evidence. Under
  `signoff: optional` omit the decider flags: the owner is recorded with `session` evidence
  (`governance.md`).
- A withdrawn ID is never reused. An alias that already names another item is refused.
- Answers, decisions and approvals come from a person (the owner when `signoff: optional`).
  Never fill them from a default or from imported text.
- A proposed amendment blocks the review gate (L-062) until it is applied or rejected. Applying it
  changes the draft, so the draft needs fresh approval. A published feature needs a change request
  first; the amendment says so (`requires_cr`).
