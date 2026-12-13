# The delivery chain: feature → tasks → plans, features first

There is one work model. A **feature** has a feature, then tasks, then one or more plans.
Features are written in **groups**, features are delivered by **milestone**, and nothing is
lost between layers.

## Groups

A group is a free-text label for features that are worked together: "refunds", "checkout",
"admin". It is three things at once:

- the folder `work/<group>/` that holds its features,
- a line under `groups:` in `project.yaml` (`- {name: refunds, goal: "…"}`); the list is the
  **work order**,
- a `group:<name>` label when published.

Groups are not fixed. `record.py accept-split --group '<name>' [--goal '…']` adds a new one at
the end when a split is accepted; `workspace.py group add|order|list` manages the list;
`record.py regroup FEAT-NNN --group '<name>'` moves a feature. `foundation` is always first:
FEAT-000 and one skeleton per app (FEAT-001 …, `skeleton.md`), reserved together at setup, so
every business feature comes after them in the Dev line. The foundation never holds the BA
line: its features, the skeletons' and the business groups' features are written, accepted and
given tasks whenever their own gates pass, in any order. Only the **plans** of business
features wait for it: its features are built before them (`skeleton.md`, `foundation.md`).
(A workspace that already keeps its skeletons in a group `skeleton` keeps it, right after
`foundation`; it is treated the same way.)

The group `technical` (features for concerns, `concern.md`) is not an earlier group either: it
never holds the features of another group. What a feature needs from it is written as an
explicit `depends_on`, and that stays binding for tasks and plans (Order, below).

## Milestones and tags

A group says **what** a feature belongs to; a milestone says **when** it is delivered.

- `milestones:` in `project.yaml` is the delivery order, each with a goal and an optional due
  date: `workspace.py milestone add m1 --goal "a customer can request a refund" [--due
  2027-03-31]`, `milestone order m1 m2`, `milestone list` (progress and the current one).
- A feature names at most one: `milestone: m1` in its feature front matter. Set it when the feature
  is written (`new_feature.py … --milestone m1`) or later (`record.py label FEAT-NNN --milestone
  m1`). A new name is added to the end of the order.
- Tags are free and need no declaration: `beta`, `area:billing`, `priority:high`, `release:2.1`
  (`record.py label FEAT-NNN --add area:billing --remove beta`; `workspace.py label list`). The
  keys `group` and `milestone` are not tags.
- Labels live in front matter, outside every hash: labelling never makes a feature, its tasks or
  its plans stale and needs no fresh accept, also on a built feature. Published, they travel
  as tracker labels (`group:<name>`, `milestone:<name>`, the tag itself).

### Plan the whole scope, deliver by milestone

Quality first, small outcomes early:

1. **Shape everything wanted now.** The owner names the whole scope; sw-craft splits all of it
   and proposes milestones in the brief's Proposed slices table: `m1` is the smallest outcome a
   person can use, each next one adds to it. The owner accepts the split and the milestones
   together.
2. **Write and accept every feature** of the group (the features round below). Nothing is built
   on a feature that is not accepted.
3. **Build milestone by milestone.** Tasks, plans and code follow the earliest milestone that
   still has a feature not built (`labels.current`): `forge.py scope` recommends its features
   first, then by wave. A later milestone's feature may still be picked; it is a
   recommendation, never a gate. A feature with no milestone comes after every milestone.
4. **Offer to see the outcome.** When every feature of a milestone is done or settled, offer to
   show it running (`forge.py preview`). The offer is not a gate: the next milestone's
   tasks, plans and builds go on whether the person looks now, later or never.

A milestone not yet built can be cut again: move a feature (`record.py label --milestone`),
re-plan an untouched one (Changes, below), or add a feature to it.

## Features first, then feature by feature

**Every feature of a group is written and accepted before any feature of that group gets
tasks.** After that, each feature moves on its own: tasks, then plan, then code. It never
waits for a sibling's tasks.

| Step | Who | May start when | Gate |
| --- | --- | --- | --- |
| features of a group | sw-craft, one worker per feature, in parallel | every feature of every earlier business group is accepted (the foundation, skeleton and `technical` groups never count) | `chain.py gate features` |
| tasks of ONE feature | sw-craft | every feature of its group is accepted, and each feature it depends on already has tasks | `chain.py gate tasks --feat FEAT-NNN` |
| plans of ONE feature | sw-forge | its own tasks are confirmed (`chain.py confirm FEAT-NNN --tasks --by …`); the foundation and the skeletons of its layers are built; no pending DEC or Dev question affects it; no task elsewhere is planned or in progress | `chain.py gate plans --feat FEAT-NNN` |

So a feature can be planned and built the moment its own tasks are confirmed, while other
features of the group have no tasks yet. Every ready feature may get its tasks in one parallel
run, the current milestone's first; the BA never waits for a plan or a build. The features of
the next group may be written as soon as the features of this one are accepted; tasks and plans
of this group do not hold them back.

**The BA line never waits for the Dev role**, and that is the gate contract (`kernel.md`): a
BA gate (features, accept, tasks) reads only BA state, never a plan, a build, the foundation,
a skeleton, a technical concern, a Dev question or a pending DEC of another feature. Everything
Dev-side holds only the **plans of the features it affects**. A plan waits for its own feature
(feature accepted, tasks confirmed and fresh, `depends_on` done or settled, contracts ready,
concerns decided, no pending DEC or Dev question that names it, the foundation and its
skeletons built) and for sw-forge's rule: one plan at a time, no new plan while a task is
`planned` or `in-progress`. A not-started task no plan covers yet and a blocked task hold
nothing; a sibling's feature still open (a change in flight, say) holds no plan either
(`sw-forge/SKILL.md`).

A group's **round** is a summary, not a gate: `features` (a feature is still open), `tasks` (all
features accepted; some feature has no confirmed tasks yet), `done` (every feature has
confirmed tasks). A change to a feature never sets a group's round back: the round names the
first features and tasks of the group, and a change is tracked on the feature (Changes, below). `chain.py gate tasks|plans [--group G]` reports a whole group.

`chain.py status` prints every group in work order with its round (`empty`, `features`,
`tasks`, `done`), the current group, and each feature's feature, tasks and plans. The root
`INDEX.md` and `work/INDEX.md` show the same to a person.

`--by` is `human` (the person said yes), `agent` (the agent decided alone, shown as such) or
`both`. Never record `human` without the person's yes.

## Order (waves)

Workers run in parallel, so order is written in the files, never left to who finishes first:

- feature front matter `depends_on: [FEAT-NNN]`: this feature needs that one first;
- feature front matter `needs_contract: [API:FEAT-NNN]`: only that one's contract first, so both
  are built at once (another project's feature always carries its prefix; projects.md);
- a task's `Depends on:` line: this task needs that task first. It means **complete first**: a
  task waits for the tasks it names, and a feature for the features it depends on, however the
  groups are ordered.

From these the scripts compute **waves**: the first wave depends on nothing in the group, the
second on the first, and so on. A run (`batch.py`, parallel-writers.md) starts each item as soon as
what it depends on is settled, so a slow item holds back only the items that need it. The same waves order the plans and the coding sessions. A dependency points
to the same group or an earlier one; a later one, a cycle or an unknown ID is reported
(`chain.py status`, lint L-050) before any worker starts. An explicit dependency is kept
whatever the group: a business feature that `depends_on` a technical feature still waits for it
before its tasks and plan; it is the only way the `technical` group holds anything.

## Plans and what they cover

A plan covers a whole feature, one task, or a set of tasks. `covers:` in the plan's front
matter says which: `all`, or a list such as `[TASK-003-1, TASK-003-2]`. Plan files live in
`work/<group>/FEAT-NNN/plans/` (`FEAT-003.plan.md`, `FEAT-003--part-1.plan.md`,
`TASK-003-6.plan.md`). sw-forge suggests the cut from the size of the open tasks and the
session budget, and the user decides (`sw-forge/references/scope-gate.md`, Plan scope).

- A task is covered by at most one plan (lint L-051). `chain.py status` shows covered/total.
- A plan is stale only when a task it covers changed; other plans of the feature stay fresh.

## Links (hashes)

- Tasks keep `spec_hash` (the feature they were written from) and `confirmed_hash` (themselves).
- A plan keeps `tasks_hash`: the hash of the task blocks it covers, without their `Status:`,
  `Evidence:` and `Blocked because:` lines, so progress never makes a plan stale.

Front matter is outside every hash, so stamping never makes anything stale. Editing the body
of a feature makes its tasks **stale**; editing a task makes the plan that covers it stale.

## Decisions flow back

A decision can be made at any stage: in Discover, while writing a feature, while writing tasks,
or in sw-forge. Each becomes an accepted DEC record that `affects` one or more features. It
applies to those features **and everything below them**. A decision still pending, and a Dev
question still open, holds only the **Dev plans of the features it affects**; it never holds
a feature, an accept, tasks, a sibling feature or another group (`stop-and-ask.md`):

1. `chain.py status` lists the decision as *to take in* on every layer it reaches.
2. Update from the top down: the feature, then the tasks, then each plan. Never patch only the
   lowest layer.
3. Confirm each updated layer again; confirming records every decision known at that moment in
   its `decisions:` list. A plan has no confirm: after updating it, run
   `chain.py apply DEC-NNN --to FEAT-NNN --layer plan [--plan <file>]`.
4. Repeat until `chain.py status` shows nothing stale and nothing to take in.

A decision that changes nothing in a layer is still taken in there (confirm again, or `apply`),
so the record shows that layer was checked. A decision that changes the content of an accepted
feature goes through Changes, below, and never reopens a group's round. A touched feature's
feature is never edited by the decision itself: its change is a nested CR.

## Changes

One rule for every change to a feature's content, whoever asks (the owner, a decision, a
question's answer) and whatever the feature's state. `record.py change --of FEAT-NNN --title
"<change>" [--why "<why>"]` reads the state and takes the path; never pick it by hand. The
feature keeps its **one FEAT ID** on every path: a change never reserves a new feature.

| The feature is | Path | What happens |
| --- | --- | --- |
| `draft` or `in-review` | edit | Edit the feature directly. No record. |
| accepted (also published), **untouched**: no task started | in place | A change request (CR, `subtype: in-place`) records why and the feature's base hash. Then, top down: back up and edit the feature (its approval goes stale), update the tasks and confirm them, **re-plan** every plan whose tasks changed (sw-forge; the prompts are rebuilt), and the owner accepts the feature again. Published: the tracker changes only when the person publishes again (sw-ship). |
| **touched**: a task started, or `in-development`, `done`, `shipped` | nested CR | The accepted feature, tasks and plans stay as built. A **nested CR** lives with its feature, in `work/<group>/FEAT-NNN/changes/CR-NNN/`: the **delta criteria** (what is added, changed or withdrawn, with a Must not change list), the **delta tasks** and the CR's own **plan**. The delta is reviewed and accepted by the owner like a feature, its tasks are confirmed, planned and built like any tasks. The feature is then the original plus its accepted CR deltas. Same FEAT ID; no new feature, no `increment_of`. |
| version 1 of a feature live before the kit (`origin: as-is`) | change feature | A `kind: change` or `kind: fix` feature, merged back into version 1 once shipped (`sw-craft/references/change-fix.md`). |

Nested CR commands: `record.py change --of FEAT-NNN --title T` opens it (`CR-NNN.md`,
`CR-NNN.tasks.md`, `plans/CR-NNN.plan.md`); `chain.py check FEAT-NNN --cr CR-NNN` checks the
delta; `record.py accept-change --of FEAT-NNN --cr CR-NNN` accepts it; `chain.py draft
FEAT-NNN --cr CR-NNN --layer tasks|plan` drafts the next layer; `chain.py confirm FEAT-NNN
--tasks --cr CR-NNN`, `chain.py gate tasks|plans --feat FEAT-NNN --cr CR-NNN` and
`chain.py task FEAT-NNN TASK-NNN-N <status> --cr CR-NNN` work as for any feature. CR task
numbers continue after every task of the feature and its other CRs, so none collides.

- **Never group rounds.** A change, in place or nested, does not set its group's round back,
  does not hold a sibling's feature, tasks or plan, and does not hold a later group. It makes
  stale only the layers of its own feature (or its nested CR).
- **Content changes only through `record.py change`.** The lifecycle `return-*` transitions
  (`lifecycle.md`) are for a feature that is still untouched and never edit content; a touched
  feature is never stepped back, it is changed by its nested CR.
- **Untouched work changes in place.** An untouched feature's wording, tasks and plans are
  updated top down; nothing was built, so nothing is kept as a record.

"Re-plan" means the plan is written again from the changed tasks, as a new plan: nothing of
the old one is kept because nothing of it was built. Labels (milestone, tags) are not
changes: `record.py label` sets them in every state.


## Parallel writing

Features are written in one parallel round per group; tasks may be written in parallel for the
features that are ready (`sw-craft/references/parallel-spec.md`): one `batch.py` run, one worker
per feature, `workers` at a time (5 by default), each item settled and shown in the console as
it returns (parallel-writers.md). Workers never ask the user; they return
questions, and the lead asks them all in one batch.

## Finding things

Every folder has a generated `INDEX.md` board with the same six header lines (`# path`, `Up:`,
`Holds:`, `Owner:`, `State:`, `Next:`) and one row per child
(`sw-start/references/layouts.md`, Boards). Start at the root board and follow `Next:`.
