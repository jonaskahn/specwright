# The delivery chain: feature → tasks → plans, features first

One model: feature → tasks → plans. Write features by **group**. Deliver by **milestone**.
Each layer keeps the hash of the layer above.

## Groups

A group is a free-text label for features worked together: "refunds", "checkout", "admin".
It is three things:

- the folder `work/<group>/` that holds its features,
- a line under `groups:` in `project.yaml` (`- {name: refunds, goal: "…"}`); the list is the
  **work order**,
- a `group:<name>` label when published.

Groups are not fixed. When a split is accepted,
`record.py accept-split --group '<name>' [--goal '…']` adds a new group at the end.
`workspace.py group add|order|list` manages the list. `record.py regroup FEAT-NNN --group '<name>'` moves a feature. `foundation` is always
first: FEAT-000 and one skeleton per app (FEAT-001 …, `skeleton.md`), reserved together at
setup, so every business feature comes after them in the Dev line. The foundation never holds
the BA line (`kernel.md`, Gates): foundation, skeleton and business features, and their design,
are written, accepted and given tasks whenever their own gates pass, in any order. Only the
**plans** of business features wait: the foundation's features are built before them
(`skeleton.md`, `foundation.md`).

The group `technical` (features for concerns, `concern.md`) is not an earlier group either: it
never holds another group's features. A feature that needs a technical feature names it in
an explicit `depends_on`, which stays binding for tasks and plans (Order, below).

## Milestones and tags

A group says **what** a feature belongs to; a milestone says **when** it is delivered.

- `milestones:` in `project.yaml` is the delivery order, each with a goal and an optional due
  date: `workspace.py milestone add m1 --goal "a customer can request a refund" [--due
  2027-03-31]`, `milestone order m1 m2`, `milestone list` (progress and the current one).
- A feature names at most one: `milestone: m1` in its front matter. Set it when the feature is
  written (`new_feature.py … --milestone m1`) or later (`record.py label FEAT-NNN --milestone
  m1`). A new name is added to the end of the order.
- Tags are free and need no declaration: `beta`, `area:billing`, `priority:high`, `release:2.1`
  (`record.py label FEAT-NNN --add area:billing --remove beta`; `workspace.py label list`). The
  keys `group` and `milestone` are not tags.
- Labels live in front matter, outside every hash. Labelling never makes a feature, its tasks
  or its plans stale and needs no fresh accept, even on a built feature. Published labels
  travel as tracker labels (`group:<name>`, `milestone:<name>`, the tag itself).

### Plan the whole scope, deliver by milestone

Quality first, small outcomes early:

1. **Shape everything wanted now.** The owner names the whole scope. sw-craft splits all of it
   and proposes milestones in the brief's Proposed slices table: `m1` is the smallest outcome a
   person can use; each next one adds to it. The owner accepts the split and the milestones
   together.
2. **Write and accept every feature** of the group (the features round below). Nothing is built
   on an unaccepted feature.
3. **Build milestone by milestone.** Tasks, plans and code follow the earliest milestone that
   still has an unbuilt feature (`labels.current`): `forge.py scope` recommends its features
   first, then by wave. A later milestone's feature may still be picked: this is a
   recommendation, never a gate. A feature with no milestone comes after every milestone.
4. **Offer to see the outcome.** When every feature of a milestone is done or settled, offer to
   show it running (`forge.py preview`). The offer is not a gate: the next milestone's tasks,
   plans and builds go on whether the person looks now, later or never.

A milestone not yet built can be cut again: move a feature (`record.py label --milestone`),
re-plan an untouched one (Changes, below), or add a feature to it.

## Features first, then feature by feature

**A feature's tasks are written with it, in its `## Tasks` section, and confirmed by its
accept** (sw-craft `task-format.md`). After that, each feature moves on its own: plan, then code. It
never waits for a sibling.

| Step | Who | May start when | Gate |
| --- | --- | --- | --- |
| features of a group | sw-craft, one worker per feature, in parallel | every feature of every earlier business group is accepted (the foundation, skeleton and `technical` groups never count) | `chain.py gate features` |
| tasks of ONE feature | sw-craft, with the feature | the feature exists, and each feature it depends on already has tasks | `chain.py gate tasks --feat FEAT-NNN` |
| plans of ONE feature | sw-forge | its own tasks are confirmed (`chain.py confirm FEAT-NNN --tasks --by …`); the foundation and the skeletons of its layers are built; no pending DEC or blocking Dev question affects it. Other plans never hold it: plans run in parallel, each task claimed by the person who plans it | `chain.py gate plans --feat FEAT-NNN` |

A feature can be planned and built once its own tasks are confirmed, even while other
features of the group are still in review. The next group's features may be written once this
group's features are accepted. This group's plans do not hold them back.

**The BA line never waits for the Dev role** (rule: `kernel.md`, Gates). A plan waits for its
own feature: feature accepted, tasks confirmed and fresh, `depends_on` done or settled,
contracts ready, concerns decided, no pending DEC or blocking Dev question that names it, the
foundation and its skeletons built. Other plans never hold it: plans run in parallel across
people and sessions, and each `planned` or `in-progress` task is held only by the person its
`Status by:` names, shared at once by commit and push (`sw-forge/references/scope-gate.md`,
Claims and take-over). A blocked task holds no claim and no feature-level wait; a task that
names it in `Depends on` still waits. A sibling's feature still open (a change in flight, say)
holds no plan either (`sw-forge/SKILL.md`).

A group's **round** is a summary, not a gate: `features` (a feature is still open), `tasks` (all
features accepted; some feature has no confirmed tasks yet), `done` (every feature has
confirmed tasks). A change to a feature never sets a group's round back: the round names the
group's first features and tasks, and the change is tracked on the feature (Changes, below).
`chain.py gate tasks|plans [--group G]` reports a whole group.

`chain.py status` prints every group in work order with its round (`empty`, `features`,
`tasks`, `done`), the current group, and each feature with its tasks and plans. The root
`INDEX.md` and `work/INDEX.md` show the same to a person.

`--by` is always given; who may confirm: `governance.md` (Who confirmed).

## Order (waves)

Workers run in parallel, so order is written in the files, never left to who finishes first:

- feature front matter `depends_on: [FEAT-NNN]`: this feature needs that one first;
- feature front matter `needs_contract: [API:FEAT-NNN]`: only that one's contract first, so both
  are built at once (another project's feature always carries its prefix; projects.md);
- a task's `Depends on:` line: this task needs that task first.

**Complete first** holds for plans and builds: a plan waits until every feature it depends on
is done or settled, and a task starts only after the tasks it names are done, however the
groups are ordered. Writing tasks waits less: only until each feature it depends on has tasks,
so a task can name a task there.

From these the scripts compute **waves**: the first wave depends on nothing in the group, the
second on the first, and so on. Waves are display and recommendation order only, never a gate:
a run (`batch.py`, parallel-writers.md) starts each item once the items it depends on have
returned, so a slow item holds back only the items that need it, and `forge.py scope` lists
plans by wave. A dependency points to the same group or an earlier one. A later group, a
cycle or an unknown ID is reported (`chain.py status`, lint L-050) before any worker starts.
An explicit dependency holds whatever the group: a business feature that `depends_on` a
technical feature waits for its tasks before writing its own, and for it to be done or
settled before its plan. This is the only way the `technical` group holds anything.

## Plans and what they cover

A plan covers one coding session: the whole feature when it fits one, else the next
session's tasks, written just before that session. `covers:` in the plan's front matter says
which: `all`, or a list such as `[TASK-003-1, TASK-003-2]`. Plan files live in
`work/<group>/FEAT-NNN/plans/` (`FEAT-003.plan.md`, `FEAT-003--session-1.plan.md`; older
`--part-N` and `TASK-003-6.plan.md` files still count). sw-forge cuts them from the size of
the open tasks and the session budget (`sw-forge/references/scope-gate.md`, Plan scope).

- A task is covered by at most one plan (lint L-051). `chain.py status` shows covered/total.
- A plan is stale only when a task it covers changed; other plans of the feature stay fresh.

## Links (hashes)

- Tasks keep `spec_hash` (the feature they were written from) and `confirmed_hash` (themselves).
- A plan keeps `tasks_hash`: the hash of the task blocks it covers, without their `Status:`,
  `Evidence:` and `Blocked because:` lines, so progress never makes a plan stale.

Front matter is outside every hash, so stamping never makes anything stale. Editing the body
of a feature makes its tasks **stale**; editing a task makes the plan that covers it stale.

## Decisions flow back

A decision can come at any stage: Discover, writing a feature, writing tasks, or sw-forge.
Each becomes an accepted DEC record that `affects` one or more features. It applies to those
features **and everything below them**. A pending decision or a blocking Dev question holds only
the **Dev plans of the features it affects**. It never holds a feature, an accept, tasks, a
sibling feature or another group (`stop-and-ask.md`):

1. `chain.py status` lists the decision as *to take in* on every layer it reaches.
2. Update from the top down: the feature, then the tasks, then each plan. Never patch only the
   lowest layer.
3. Confirm each updated layer again; confirming records every decision known at that moment in
   its `decisions:` list. A plan has no confirm: after updating it, run
   `chain.py apply DEC-NNN --to FEAT-NNN --layer plan [--plan <file>]`.
4. Repeat until `chain.py status` shows nothing stale and nothing to take in.

A decision that changes nothing in a layer is still taken in there (confirm again, or `apply`),
so the record shows that layer was checked. A decision that changes the content of an accepted
feature goes through Changes, below, and never reopens a group's round. The decision itself
never edits a touched feature: its change is a nested CR.

## Changes

One rule for every change to a feature's content, whoever asks (the owner, a decision, a
question's answer) and whatever the feature's state. `record.py change --of FEAT-NNN --title
"<change>" [--why "<why>"]` reads the state and takes the path; never pick it by hand. The
feature keeps its **one FEAT ID** on every path: a change never reserves a new feature.

| The feature is | Path | What happens |
| --- | --- | --- |
| `draft` or `in-review` | edit | Edit the feature directly. An answered question's amendment is applied with `record.py amend apply AMD-NNN`. No other record. |
| accepted (also published), **untouched**: no task started | in place | A change request (CR, `subtype: in-place`) records why and the feature's base hash. Then, top down: back up and edit the feature (its approval goes stale), update the tasks and confirm them, **re-plan** every plan whose tasks changed (sw-forge; the prompts are rebuilt), and the owner accepts the feature again. Published: the tracker changes only when the person publishes again (sw-ship). |
| **several features**, or the same words in any number of them | one nested CR | One CR for the whole change, kept under the first touched feature; `affects` lists them all. One accept. A feature nobody started takes its new text at the accept, a touched one when the CR is built. |
| **touched**: a task started, or `in-development`, `done`, `shipped`, or version 1 of a feature live before the kit (`origin: as-is`) | nested CR | A **nested CR** carries the change, in `work/<group>/FEAT-NNN/changes/CR-NNN/`: its **Delta**, its **tasks** and its own **plan**. The owner accepts the Delta once; its tasks are confirmed, planned and built like any tasks. The feature's text takes the change when the last of them is done, so it always says what is built. Same FEAT ID; no new feature. Version 1 has no tasks and no plan; its gaps and changes come as nested CRs. |

Nested CR commands: `record.py change --of FEAT-NNN [--of FEAT-NNN…] --title T` opens it
(`CR-NNN.md`, `CR-NNN.tasks.md`, `plans/CR-NNN.plan.md`); `--was "<words>" --now "<words>"` writes
its whole Delta, and without `--of` finds every feature that says them. `chain.py check FEAT-NNN
--cr CR-NNN` checks the delta, says its size and what it leaves behind; `record.py accept-change --of FEAT-NNN --cr CR-NNN --by …` accepts it; `chain.py draft
FEAT-NNN --cr CR-NNN --layer tasks|plan` drafts the next layer; `chain.py confirm FEAT-NNN
--tasks --cr CR-NNN --by …` and `chain.py gate tasks|plans --feat FEAT-NNN --cr CR-NNN` work as for
any feature. Its tasks move with sw-forge: `forge.py plan --feat FEAT-NNN --cr CR-NNN`,
`task_prompts.py --cr CR-NNN`, then `forge.py session start|end CR-NNN/1`. CR task numbers continue
after every task of its home feature and that feature's other CRs, so none collides. When another
CR changed a feature first, read it again and run `chain.py rebase FEAT-NNN --cr CR-NNN`.

- **Never group rounds.** A change, in place or nested, never sets its group's round back and
  never holds a sibling's feature, tasks or plan, or a later group. It makes stale only the
  layers of the features it names (or its nested CR).
- **Content changes only through `record.py change`.** The lifecycle `return-*` transitions
  (sw-start `lifecycle.md`) are for an untouched feature and never edit content. A touched feature is
  never stepped back, and nobody edits it by hand: its nested CR writes the new text.
- **Untouched work changes in place.** An untouched feature's wording, tasks and plans are
  updated top down; nothing was built, so nothing is kept as a record.

"Re-plan" means writing a new plan from the changed tasks. Nothing of the old one is kept,
because nothing of it was built. Labels (milestone, tags) are not
changes: `record.py label` sets them in every state.


## Parallel writing

Features are written in one parallel round per group; tasks may be written in parallel for the
features that are ready (`sw-craft/references/parallel-spec.md`): one `batch.py` run, one worker
per feature, as many at once as the host runs, each item checked and shown in the console as
it returns (parallel-writers.md). Workers never ask the user. They return questions, and the
lead asks them all in one batch.

## Finding things

Every folder has a generated `INDEX.md` board with the same six header lines (`# path`, `Up:`,
`Holds:`, `Owner:`, `State:`, `Next:`) and one row per child
(`sw-start/references/layouts.md`, Boards). Start at the root board and follow `Next:`.
