# The delivery chain: story → tasks → plans, one group at a time

There is one work model. A **feature** has a story, then tasks, then one or more plans.
Features are worked in **groups**, and nothing is lost between layers.

## Groups

A group is a free-text label for features that are worked together: "refunds", "checkout",
"admin". It is three things at once:

- the folder `work/<group>/` that holds its features,
- a line under `groups:` in `project.yaml` (`- {name: refunds, goal: "…"}`); the list is the
  **work order**,
- a `group:<name>` label when published.

Groups are not fixed. `record.py accept-split --group '<name>' [--goal '…']` adds a new one at
the end when a split is accepted; `workspace.py group add|order|list` manages the list;
`record.py regroup FEAT-NNN --group '<name>'` moves a feature. `foundation` (FEAT-000) is
always first. Other labels go in a story's `tags: []`; tags never change the order of work.

## Rounds

Each group goes through two rounds, then the next group starts:

| Round | Who writes | Starts when | Ends when |
| --- | --- | --- | --- |
| stories | sw-craft, one worker per feature, in parallel | `chain.py gate stories`: every earlier group has finished both rounds | every story of the group is accepted (`review.py accept … --by …`) |
| tasks | sw-craft, one worker per feature, in parallel | `chain.py gate tasks`: every story of the group is accepted | every tasks file is confirmed (`chain.py confirm FEAT-NNN --tasks --by …`) |

Plans are not a round. sw-forge may plan a feature as soon as that feature's own story is
accepted and its tasks are confirmed (`chain.py gate plans --feat FEAT-NNN`); a sibling never
holds it back. `chain.py gate plans [--group G]` checks a whole group.

`chain.py status` prints every group in work order with its round (`empty`, `stories`,
`tasks`, `done`), the current group, and each feature's story, tasks and plans. The root
`INDEX.md` and `work/INDEX.md` show the same to a person.

`--by` is `human` (the person said yes), `agent` (the agent decided alone, shown as such) or
`both`. Never record `human` without the person's yes.

## Order inside a round (waves)

Workers run in parallel, so order is written in the files, never left to who finishes first:

- story front matter `depends_on: [FEAT-NNN]`: this feature needs that one first;
- a task's `Depends on:` line: this task needs that task first.

From these the scripts compute **waves**: the first wave depends on nothing in the group, the
second on the first, and so on. Workers of one wave run together; the next wave starts when the one before
it has returned. The same waves order the plans and the coding sessions. A dependency points
to the same group or an earlier one; a later one, a cycle or an unknown ID is reported
(`chain.py status`, lint L-050) before any worker starts.

## Plans and what they cover

A plan covers a whole feature, one task, or a set of tasks. `covers:` in the plan's front
matter says which: `all`, or a list such as `[TASK-003-1, TASK-003-2]`. Plan files live in
`work/<group>/FEAT-NNN/plans/` (`FEAT-003.plan.md`, `FEAT-003--part-1.plan.md`,
`TASK-003-6.plan.md`). sw-forge suggests the cut from the size of the open tasks and the
session budget, and the user decides (`sw-forge/references/scope-gate.md`, Plan scope).

- A task is covered by at most one plan (lint L-051). `chain.py status` shows covered/total.
- A plan is stale only when a task it covers changed; other plans of the feature stay fresh.

## Links (hashes)

- Tasks keep `spec_hash` (the story they were written from) and `confirmed_hash` (themselves).
- A plan keeps `tasks_hash`: the hash of the task blocks it covers, without their `Status:`,
  `Evidence:` and `Blocked because:` lines, so progress never makes a plan stale.

Front matter is outside every hash, so stamping never makes anything stale. Editing the body
of a story makes its tasks **stale**; editing a task makes the plan that covers it stale.

## Decisions flow back

A decision can be made at any stage: in Discover, while writing a story, while writing tasks,
or in sw-forge. Each becomes an accepted DEC record that `affects` one or more features. It
applies to those features **and everything below them**:

1. `chain.py status` lists the decision as *to take in* on every layer it reaches.
2. Update from the top down: the story, then the tasks, then each plan. Never patch only the
   lowest layer.
3. Confirm each updated layer again; confirming records every decision known at that moment in
   its `decisions:` list. A plan has no confirm: after updating it, run
   `chain.py apply DEC-NNN --to FEAT-NNN --layer plan [--plan <file>]`.
4. Repeat until `chain.py status` shows nothing stale and nothing to take in.

A decision that changes nothing in a layer is still taken in there (confirm again, or `apply`),
so the record shows that layer was checked. A decision that reopens a story of a finished
group puts that group back in its stories round; later groups wait at their next gate.

## Parallel rounds

Stories and tasks are each written in one parallel round (`sw-craft/references/parallel-spec.md`):
one worker per feature, at most 5 at a time, in waves. Workers never ask the user;
they return questions, and the lead asks them all in one batch.

## Finding things

Every folder has a generated `INDEX.md` board with the same six header lines (`# path`, `Up:`,
`Holds:`, `Owner:`, `State:`, `Next:`) and one row per child
(`sw-start/references/layouts.md`, Boards). Start at the root board and follow `Next:`.
