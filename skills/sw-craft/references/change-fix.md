# Changing a feature: in place, nested CR, or change feature

Every change starts with one command; it reads the feature's state and takes the path
(`_shared/references/chain.md`, Changes):

    record.py change --of FEAT-NNN --title "<the change>" --why "<why>"

| The feature is | Path | Then |
| --- | --- | --- |
| `draft`, `in-review` | edit | Edit the feature; no record. |
| accepted or published, untouched (no task started) | **in place** | Below: Apply in place. |
| touched (a task started) or built (`done`, `shipped`) | **nested CR** | Below: Nested CR. Same FEAT ID; the change lives in `work/<group>/FEAT-NNN/changes/CR-NNN/`. |
| version 1 of a feature live before the kit (`origin: as-is`) | **change feature** | Below: Change or fix. |

## Apply in place (accepted, untouched)

The CR (`records/changes/CR-NNN--*.md`, `subtype: in-place`) holds the Why, the Delta, Must not
change and the proposed wording. Fill those three sections first; `cr.py check --cr CR-NNN`
keeps the Delta valid and the base hash current. Then, top down, in one run:

1. `record.py backup work/<group>/FEAT-NNN/FEAT-NNN.feature.md`, then edit the feature by the
   Delta. Its approval goes stale by itself (the hash moved).
2. Update the tasks the change reaches; confirm them again (`chain.py confirm FEAT-NNN --tasks`).
   Unchanged tasks keep their status.
3. Each plan that covers a changed task is stale: sw-forge writes it again from the tasks (a
   new plan; nothing of the old one was built), and the session prompts are rebuilt.
4. The owner accepts the feature again (review, as usual). A published feature is updated on the
   tracker only when the person publishes again (sw-ship).

A change that would reach a task someone started is not in place any more: run
`record.py change` again; it answers nested CR. A change never reserves a new feature, never
sets its group's round back, and never holds a sibling feature or a later group.

## Nested CR (touched or built)

The feature stays as built: its accepted feature, tasks, plans and evidence are not edited. The
change is a CR nested under it, `work/<group>/FEAT-NNN/changes/CR-NNN/`, holding:

- the **delta criteria**: what is added (`new`), changed, withdrawn (Source = reason) or kept,
  as a Delta table, plus a Must not change list for the criteria whose tests stay green;
- the **delta tasks**: only the work the change needs; IDs continue the feature's numbering and
  are never reused;
- the CR's own **plan**, written by sw-forge.

The owner accepts the delta like a feature (review, hash, fresh accept); its tasks are confirmed
(`chain.py confirm`); sw-forge plans and builds them; the feature is then the original plus
its accepted deltas. While the CR is in flight the rest of the feature is untouched, and a
sibling feature, another group and every BA gate carry on. A Dev question or pending DEC
of the CR holds only the CR's plan.

## Version 1, change and fix (features live before the kit)

All three are FEAT features with the canonical sections; front matter says which kind.

## Version 1 of an existing feature (from sw-craft, shape as-is or complete)
- After the owner confirmed the asked rows: `analyze.py confirm <target>`, then
  `scripts/merge.py v1 --feat FEAT-NNN --analysis <target>` (sets `origin: as-is`,
  `version: 1`, `analysis:`; refuses an unconfirmed analysis).
- ACs: only the rows confirmed done (cite the analysis rows in Context, not the code lines).
- Accepted version 1 needs no plan: it is already built. Gaps become a change.

## Change (`kind: change`) or fix (`kind: fix`)
Front matter: `kind: change|fix`, `changes: FEAT-TTT`, then run `scripts/merge.py base --change
FEAT-NNN` to record `base_hash`. The change's own ACs hold the new or corrected behaviour.
Add two subsections at the end of Context (the canonical sections stay in order):

```markdown
### Delta

| Target | Action | Source |
| --- | --- | --- |
| AC-001-1 | change | AC-007-1 |
| new | add | AC-007-2 |
| AC-001-3 | remove | refunds by cheque dropped — DEC-004 |

### Must not change

AC-001-2, AC-001-4 — regression tests stay green.
```

- Actions: add (target `new`), change, remove (Source = reason), keep.
- A fix: one divergent row; Context says "code wrong: <analysis row, CODE cite>".
- Spec wrong, code right: no fix; correct the target feature through review instead.
- Completion change (shape complete): Delta rows `add` for missing, `change` for partial.
- `merge.py check --change FEAT-NNN` before review: base current, rows valid, guards listed.

## Ship and merge (git is the record)
1. The user says it is shipped. Pre-ship check: `analyze.py new FEAT-NNN --verify` (one row
   per AC of the change), cite the code, `finish.py --skill sw-craft --item FEAT-NNN.verify`.
2. `merge.py ship --change FEAT-NNN` refuses unless every AC row is done (or the owner gives
   `--accept-gaps "<reason>"`, kept as `ship_note`); records `root@commit` for each git code root.
3. Edit the target per Delta: copy changed/added AC text verbatim (new IDs continue the
   target's numbering), turn removed ACs into `~~AC-001-3~~ withdrawn — FEAT-NNN`, and copy
   the change's Business rules lines into the target's (replacing the rule they change).
4. `merge.py finish --change FEAT-NNN`: verifies the text, bumps `version`, adds a `changelog`
   line, marks the change `superseded` with `merged_into`. Old versions live in git history.
5. The target's text changed, so it returns to sw-craft for the owner's finalize.
6. Jira status (optional, opt-in): see `../sw-ship/references/status-sync.md`.
