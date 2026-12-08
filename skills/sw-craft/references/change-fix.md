# Changing a feature: in place, increment, or change story

Every change starts with one command; it reads the feature's state and takes the path
(`_shared/references/chain.md`, Changes):

    record.py change --of FEAT-NNN --title "<the change>" --why "<why>"

| The feature is | Path | Then |
| --- | --- | --- |
| `draft`, `in-review` | edit | Edit the story; no record. |
| accepted or published, untouched (no task started) | **in place** | Below: Apply in place. |
| touched (a task started) or built (`done`, `shipped`) | **increment** | A new feature in the same group carries only the change; write its story with `increment_of`, `depends_on` and a Must not change list, then accept, tasks, plan, build. |
| version 1 of a feature live before the kit (`origin: as-is`) | **change story** | Below: Change or fix. |

## Apply in place (accepted, untouched)

The CR (`records/changes/CR-NNN--*.md`, `subtype: in-place`) holds the Why, the Delta, Must not
change and the proposed wording. Fill those three sections first; `cr.py check --cr CR-NNN`
keeps the Delta valid and the base hash current. Then, top down, in one run:

1. `record.py backup work/<group>/FEAT-NNN/FEAT-NNN.story.md`, then edit the story by the
   Delta. Its approval goes stale by itself (the hash moved).
2. Update the tasks the change reaches; confirm them again (`chain.py confirm FEAT-NNN --tasks`).
   Unchanged tasks keep their status.
3. Each plan that covers a changed task is stale: sw-forge writes it again from the tasks (a
   new plan; nothing of the old one was built), and the session prompts are rebuilt.
4. The owner accepts the story again (review, as usual). A published story is updated on the
   tracker only when the person publishes again (sw-ship).

A change that would reach a task someone started is not in place any more: run
`record.py change` again; it answers increment.

## Version 1, change and fix (features live before the kit)

All three are FEAT stories with the canonical sections; front matter says which kind.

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
- Spec wrong, code right: no fix; correct the target story through review instead.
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
