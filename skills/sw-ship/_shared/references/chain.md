# The delivery chain: story → tasks → plans, stories first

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

## Stories first, then feature by feature

**Every story of a group is written and accepted before any feature of that group goes
deeper.** After that, each feature moves on its own: tasks, then plan, then code. It never
waits for a sibling's tasks.

| Step | Who | May start when | Gate |
| --- | --- | --- | --- |
| stories of a group | sw-craft, one worker per feature, in parallel | every story of every earlier group is accepted | `chain.py gate stories` |
| tasks of ONE feature | sw-craft | every story of its group is accepted, and each feature it depends on already has tasks | `chain.py gate tasks --feat FEAT-NNN` |
| plans of ONE feature | sw-forge | its own tasks are confirmed (`chain.py confirm FEAT-NNN --tasks --by …`) | `chain.py gate plans --feat FEAT-NNN` |

So a feature can be planned and built the moment its own tasks are confirmed, while other
features of the group have no tasks yet. Tasks may still be written for several features at
once (in waves), but nothing requires it. The stories of the next group may be written as
soon as the stories of this one are accepted; tasks and plans of this group do not hold them
back. What still holds a plan back is sw-forge's own rule: one plan at a time, and no new plan
while a plan has a task that is not done (`sw-forge/SKILL.md`).

A group's **round** is a summary, not a gate: `stories` (a story is still open), `tasks` (all
stories accepted; some feature has no confirmed tasks yet), `done` (every feature has
confirmed tasks). `chain.py gate tasks|plans [--group G]` reports a whole group.

`chain.py status` prints every group in work order with its round (`empty`, `stories`,
`tasks`, `done`), the current group, and each feature's story, tasks and plans. The root
`INDEX.md` and `work/INDEX.md` show the same to a person.

`--by` is `human` (the person said yes), `agent` (the agent decided alone, shown as such) or
`both`. Never record `human` without the person's yes.

## Order (waves)

Workers run in parallel, so order is written in the files, never left to who finishes first:

- story front matter `depends_on: [FEAT-NNN]`: this feature needs that one first;
- story front matter `needs_contract: [API:FEAT-NNN]`: only that one's contract first, so both
  are built at once (another project's feature always carries its prefix; projects.md);
- a task's `Depends on:` line: this task needs that task first.

From these the scripts compute **waves**: the first wave depends on nothing in the group, the
second on the first, and so on. A run (`batch.py`, parallel-writers.md) starts each item as soon as
what it depends on is settled, so a slow item holds back only the items that need it. The same waves order the plans and the coding sessions. A dependency points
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
group puts that group back in its stories round; later groups wait at their next gate. A
built (`done`) feature is never reopened: a decision that changes it becomes an increment
(`record.py increment --of FEAT-NNN`), a new feature in the same group (kitlib/increment.py).

## Parallel writing

Stories are written in one parallel round per group; tasks may be written in parallel for the
features that are ready (`sw-craft/references/parallel-spec.md`): one `batch.py` run, one worker
per feature, `workers` at a time (5 by default), each item settled and shown in the console as
it returns (parallel-writers.md). Workers never ask the user; they return
questions, and the lead asks them all in one batch.

## Finding things

Every folder has a generated `INDEX.md` board with the same six header lines (`# path`, `Up:`,
`Holds:`, `Owner:`, `State:`, `Next:`) and one row per child
(`sw-start/references/layouts.md`, Boards). Start at the root board and follow `Next:`.
