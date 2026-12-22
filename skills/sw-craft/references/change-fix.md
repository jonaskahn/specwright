# Changing a feature: in place or nested CR

One command starts every change. It reads the feature's state and picks the path
(`_shared/references/chain.md`, Changes):

    record.py change --of FEAT-NNN --title "<the change>" --why "<why>"

| The feature is | Path |
| --- | --- |
| `draft`, `in-review` | Edit the feature. No record. |
| accepted or published, untouched (no task started) | **In place**, below. |
| touched (a task started, or `in-development`), built (`done`, `shipped`), or version 1 of a feature live before the kit (`origin: as-is`) | **Nested CR**, below. |

**A change to a feature with screens** (it has a `design/` folder, design keys, or a
screen-map row) is design work first when `tooling.design_skill` is set. Both commands print
the step; follow it before you write any task:

| The change touches | First |
| --- | --- |
| screens, layout, look or a component | `design_handoff.py gate --feat FEAT-NNN --set plan`, `redesign --feat FEAT-NNN --notes "<the change>"`, then `brief --mode redesign` through the named skill, `result`, `confirm` (`_shared/references/design-handoff.md`) |
| rules or data only | nothing: no design step |

The CR's tasks build the confirmed design. No task of a CR draws a screen, writes DESIGN.md or
a static preview; the plan waits for the confirm.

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

## Nested CR (touched, built, or version 1)

The built feature, tasks, plans and evidence stay as they are. The CR lives in
`work/<group>/FEAT-NNN/changes/CR-NNN/` and holds:

- **Delta criteria**: a Delta table of added (`new`), changed, withdrawn (Source = reason) or
  kept criteria, plus Must not change (criteria whose tests stay green).
- **Delta tasks**: only the work the change needs. IDs continue the feature's numbering.
- **The CR's plan**, written by sw-forge.

```markdown
| Target | Action | Source |
| --- | --- | --- |
| AC-001-1 | change | refund window is now 30 days — DEC-004 |
| new | add | partial refunds — owner, 2026-12-01 |
| AC-001-3 | remove | refunds by cheque dropped — DEC-004 |
```

The owner accepts the delta like a feature. Its tasks are confirmed, planned and built like
any tasks. The feature is then the original plus its accepted deltas. A blocking Dev question
or pending DEC of the CR holds only the CR's plan.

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
