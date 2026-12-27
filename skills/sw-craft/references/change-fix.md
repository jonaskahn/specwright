# Changing features: in place or nested CR

One command starts every change. It reads the features' state and picks the path
(`_shared/references/chain.md`, Changes):

    record.py change --of FEAT-NNN --title "<the change>" --why "<why>"

| The feature is | Path |
| --- | --- |
| `draft`, `in-review` | Edit the feature. No record. |
| accepted or published, untouched (no task started) | **In place**, below. |
| several features, or words that change (`--was`, `--now`) | **One nested CR**, below. |
| touched (a task started, or `in-development`), built (`done`, `shipped`), or version 1 of a feature live before the kit (`origin: as-is`) | **Nested CR**, below. |

**A change to a feature with screens** (it has a `design/` folder, design keys, or a
screen-map row) is design work first when `tooling.design_skill` is set. Both commands print
the step; follow it before you write any task:

| The change touches | First |
| --- | --- |
| screens, layout, look or a component | `design_handoff.py gate --feat FEAT-NNN --set plan`, `redesign --feat FEAT-NNN --notes "<the change>" --depth keep` (`screen` when they want a new look for these screens), then `brief --mode redesign` through the named skill, `result`, `confirm` (`_shared/references/design-handoff.md`) |
| rules or data only | nothing: no design step |

The CR's tasks build the confirmed design. The plan's DoD then
holds the design review of the built screens (`design-handoff.md`). No task of a CR draws a
screen, writes DESIGN.md or a static preview; the plan waits for the confirm.

A change keeps the FEAT ID. It never reserves a new feature, never sets the group's round back,
and never holds a sibling or a later group.

## In place (accepted, untouched)

The CR (`records/changes/CR-NNN--*.md`, `subtype: in-place`) holds Why, Delta, Must not change
and the proposed wording. Fill those first. `cr.py check --cr CR-NNN` keeps the Delta valid and
the base hash current. (`cr.py` is for these in-place records; a nested CR is checked with
`_shared/scripts/chain.py check FEAT-NNN --cr CR-NNN`.) Then, top down, in one run:

1. `record.py backup work/<group>/FEAT-NNN/FEAT-NNN.feature.md`, then edit the feature by the
   Delta. Its approval goes stale (the hash moved).
2. Update the tasks the change reaches. Confirm again: `chain.py confirm FEAT-NNN --tasks --by …`.
   Unchanged tasks keep their status.
3. sw-forge writes each plan that covers a changed task again. Prompts are rebuilt.
4. The owner accepts the feature again. A published feature changes on the tracker only when
   the person publishes again (sw-ship).

If the change would reach a started task, run `record.py change` again. It answers nested CR.

## Nested CR (touched, built, version 1, or several features)

**One change, one CR**, however many features it reaches. Never open one per feature. It lives
under the first touched feature, in `work/<group>/FEAT-NNN/changes/CR-NNN/`, and holds the Delta,
its tasks and its plan. `affects` lists every feature.

The same words change in many places (a status name, a label, a limit):

    record.py change --was "Pending approval" --now "Waiting for finance" --title "…" --why "…"

It finds every feature that says them and writes the whole Delta. Show the owner the table; ask
for the accept. Add `--of FEAT-NNN` for only some features.

Anything else: `record.py change --of FEAT-001 --of FEAT-002 …`, then fill the Delta. One row per
feature and action:

```markdown
| Story | Target | Action | Was | Now | Source |
| --- | --- | --- | --- | --- | --- |
| FEAT-001 | AC-001-1, BR-001 | reword | "14 days" | "30 days" | |
| FEAT-002 | AC-002-3 | change | | | DEC-004 |
| FEAT-002 | new | add | | | owner, 2026-12-01 |
| FEAT-001 | AC-001-3 | remove | | | refunds by cheque dropped, DEC-004 |
```

- `reword` swaps words in the criteria, rules and NFRs it names, or in the whole feature (`all`).
  Prefer it: it needs no new criterion text. It is the only way to change a rule.
- `change` and `add` write the full criterion under Delta criteria (`Changes: AC-002-3`,
  `Changes: new FEAT-002`). `remove` gives the reason as Source. `keep` records a criterion left
  as it is.
- A rule that moves needs its own `reword` row beside the criteria (Target `BR-001`, the old words
  under Was, the new under Now), with those two columns in the table. Nothing else carries a rule
  into the feature and the build brief; `chain.py check` refuses wording that no row carries.
- What the table does not name stays, and its tests stay green. Write a Must not change section
  only to name criteria this change could easily break.

`chain.py check FEAT-NNN --cr CR-NNN` says what is missing, what the change leaves behind (other
features that say the old words, pictures to draw again) and its **size**:

| Size | What | Form |
| --- | --- | --- |
| small | only words change | the table; one task |
| medium | up to 4 criteria written | table and criteria; one task, or one per layer |
| large | up to 12 | tasks by outcome or layer; more than one session |
| split | more | one CR per outcome |
| new feature | mostly new behaviour | shape a feature instead |

The size is advice. Say it in one line; the owner decides.

After the accept: `chain.py draft FEAT-NNN --cr CR-NNN` writes **one task for the whole change**
(`Traces to: CR-NNN`). Split it only when layers or outcomes differ. Never one task per criterion.
A feature nobody started takes its new text at the accept; a touched one when the last CR task is
done. A criterion keeps its ID, an added one gets the feature's next free ID, a removed one leaves a
tombstone. The accept of the CR is the accept of that text; never edit a touched feature by hand. A
blocking Dev question or pending DEC of the CR holds only the CR's plan.

Kinds of delta on version 1 (from an as-is analysis):
- **Completion**: `add` for missing rows, `change` for partial rows.
- **Fix** (code wrong): one `change` row; Source cites the analysis row and CODE cite.
- Spec wrong, code right: correct the wording of version 1, not the code. Before accept, edit
  the draft; after accept, through a nested CR (`record.py change`).

## Version 1 of an existing feature (shape as-is or complete)

1. The owner confirms the asked rows; then run `analyze.py confirm <target> --confirmed-by-owner`.
2. `scripts/merge.py v1 --feat FEAT-NNN --analysis <target>` sets `origin: as-is`,
   `version: 1`, `analysis:`. It refuses an unconfirmed analysis.
3. ACs hold only rows confirmed done. Cite the analysis rows in Context, not code lines.
4. Accepted version 1 has no tasks and no plan: it is already built. Gaps become a nested CR.

To check a change against the code before calling it shipped, run
`analyze.py new FEAT-NNN --verify` (one row per AC). Jira status sync (opt-in):
`../sw-ship/references/status-sync.md`.
