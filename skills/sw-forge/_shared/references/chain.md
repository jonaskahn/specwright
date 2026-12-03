# The delivery chain: epic → story → tasks → plan

Work moves one layer at a time, and every layer stays connected to the one above it. This file
describes the `layered` work layout in full; the `compact` layout (feature → plan) keeps the
same links and decisions with fewer gates (Compact layout, below; `layout.md`).

## Layers and gates

| Layer | Written by | Confirmed by | Next layer starts when |
|---|---|---|---|
| Epics | sw-craft, after the split | `chain.py confirm EPIC-NNN --by …` | `chain.py gate stories` passes: every epic of the batch confirmed |
| Stories | sw-craft, parallel story round | `review.py accept … --by …` | `chain.py gate tasks` passes: every story accepted and fresh |
| Tasks | sw-craft, parallel tasks round | `chain.py confirm FEAT-NNN --tasks --by …` | `chain.py gate plans` passes: every tasks file confirmed and fresh |
| Plans and prompts | sw-forge | — (`tasks.py --mark-ready` links the plan to its tasks) | — |

The batch is every epic of the scope, or the epics named with `--epic`. sw-forge refuses a
feature until the whole tasks layer of its epics passes the plans gate: no implementation plan
is ever written before the tasks exist and are confirmed.

`--by` is `human` (the person said yes), `agent` (the agent decided alone, shown as such) or
`both`. Never record `human` without the person's yes.

## Links (hashes)

- A story keeps `epic_hash` for each epic it belongs to (recorded at accept).
- Tasks keep `spec_hash` (the story) and `confirmed_hash` (themselves).
- A plan keeps `tasks_hash` (the tasks).

Front matter is outside every hash, so stamping never makes anything stale. Editing the body of
any item makes everything below it **stale** in `chain.py status` and in the gates.

## Decisions flow back

A decision can be made at any stage: in Discover, while writing a story, while writing tasks,
or in sw-forge. Each becomes an accepted DEC record that `affects` one or more EPIC or FEAT
items. It applies to those items **and everything below them**:

1. `chain.py status` lists the decision as *to take in* on every layer it reaches.
2. Update from the top down: the epic (if affected), then the story, then the tasks, then the
   plan. Never patch only the lowest layer.
3. Confirm each updated layer again; confirming records every decision known at that moment in
   its `decisions:` list. The plan has no confirm: after updating it, run
   `chain.py apply DEC-NNN --to FEAT-NNN --layer plan`.
4. Repeat until `chain.py status` shows nothing stale and nothing to take in.

A decision that changes nothing in a layer is still taken in there (confirm again, or `apply`),
so the record shows that layer was checked.

## Compact layout

`chain.py status` starts with the layout. In `compact`:

| Layer | Written by | Confirmed by | Next starts when |
|---|---|---|---|
| Feature (story and tasks) | sw-craft, one round | `review.py accept … --by …` accepts the story and confirms its fresh tasks | `chain.py gate plans --feat FEAT-NNN` passes: that feature's story and tasks |
| Plan and prompts | sw-forge | — | — |

- There is no epics layer. An epic that exists is a group: it is never confirmed, an edit of
  it makes no story stale, and `gate stories` and `gate tasks` always pass.
- A feature is gated alone; an unfinished sibling never holds it back.
- Hashes are unchanged: tasks keep `spec_hash` and `confirmed_hash`, a plan keeps
  `tasks_hash`. An edited story still makes its tasks stale, and stale tasks refuse the accept.
- Tasks written or changed after the accept are confirmed with
  `chain.py confirm FEAT-NNN --tasks --by …`.
- Decisions flow back the same way: story, then tasks, then plan.

## Parallel rounds

Stories and tasks are each written in one parallel round (`sw-craft/references/parallel-spec.md`):
one worker per feature, at most 5 at a time, in dependency waves. Workers never ask the user;
they return questions, and the lead asks them all in one batch.
