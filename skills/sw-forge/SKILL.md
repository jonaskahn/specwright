---
name: sw-forge
description: Detects the state of accepted work, recommends the next feature (earliest milestone first), suggests how to cut it into plans by size, then writes detailed implementation plans and session-sized prompts from accepted features and confirmed tasks. Plans run in parallel across people and sessions: each claims the tasks it plans and shares the claim at once. Records task progress and evidence, verifies a finished feature and offers to show it running. Use when planning or re-planning FEAT-001, generating task order or prompts, recording task progress, verifying a feature, or previewing it. With no feature named, shows a scope menu instead of planning everything. Do NOT use for features, task definitions or changes to them (use sw-craft), publishing (use sw-ship), or writing code.
---

# sw-forge

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

The Dev role. Read an accepted feature with confirmed tasks, write the detailed plan, stop.
sw-forge writes no code, runs no test and writes nothing in a code root. Whoever follows the
session prompts writes the code: this agent when the person picks "implement now", or another
agent.

Read first, once per session: `_shared/references/kernel.md`, `_shared/references/station.md`. Artifacts follow `_shared/references/agent-style.md`.
In `agents`, `_shared/scripts/agents.py rules --skill sw-forge --cwd <project>` prints the part of
these three that applies.
Every other file only when a step or a table below names it.

## Writes

`work/<group>/FEAT-NNN/plans/*.plan.md` (one plan for the feature, or one per task or set of
tasks; `covers:` says which), `work/<group>/FEAT-NNN/plans/prompts/` (derived), the
`Status:`, `Evidence:` and `Checks:` lines of the feature's tasks, and the `status:` of the
plans and the feature, which follow the tasks through `scripts/forge.py plan|status|verify`.
When the owner decides a deferred foundation here: the `tooling` answers in `stack.yaml`
through `_shared/scripts/foundation.py set`, the skeleton answers (`_shared/scripts/skeleton.py set`), and the stack profile (`_shared/scripts/stack.py advise|lock`) when planning is blocked on it (nothing else).

## Steps

Recap before you open a file, and brief a feature or plan you wrote (kernel.md, Data).

Status first and last (kernel.md): the first command on each item is `_shared/scripts/agents.py working <ITEM>... --skill sw-forge --doing "<a few words>"`; the last is Finish, with `--item` for each item. A build session has its own two: the Start and End commands on top of each `SESSION-n.md`.

1. `scripts/forge.py scope` — detect the state without writing: per accepted feature its
   tasks, plan, in-flight work, blockers, milestone and wave, plus the recommendation.
2. `scripts/tasks.py --feat FEAT-NNN` — refuses a feature that is not accepted with a current
   approval, or whose tasks are missing, unconfirmed or stale (`_shared/scripts/chain.py gate
   plans --feat FEAT-NNN`). Not passing → hand back to sw-craft (`_shared/references/chain.md`).
3. **Choose what to plan** (`references/scope-gate.md`), from `forge.py scope`:
   - **Plans run in parallel.** Claims, take-over, blocked tasks and what each plan waits for
     are in `references/scope-gate.md` (Claims and take-over, Order). Planning claims a free
     task (`Status by:`) and pushes the claim at once; `git pull` before you plan. Take over a
     task only after the person who holds it says yes. **Nothing ready** (`gate: stop`) → say
     who builds what and what waits, and stop: write no plan and no code. **A change request
     of built work** (`gate: change`, or any row in `changes`) → its `next` line says the step.
   - **Order.** The foundation leads, then the skeletons, then the current milestone, the wave
     and the ID (`references/scope-gate.md`, Order). The person may pick any eligible feature;
     a later milestone is never refused. The foundation and the skeletons hold **plans** only,
     never the features or tasks sw-craft writes. So a feature may reach you with tasks
     confirmed before they are built.
   - One named, eligible feature with a clean state proceeds. Its own in-flight work or an
     existing plan → confirm first. Nothing named → the scope menu, the next feature recommended.
   - `gate: stack` (a feature writes code and the stack is not locked) → lock it
     yourself with `stack.options` or the stack advisor (`_shared/references/stack-advisor.md`),
     on the owner's yes and with no hand-back, before any plan.
   - `gate: foundation` (the owner deferred it) → ask once with `foundation.options` and the
     `foundation.waiting` features (`_shared/references/foundation.md`, Decide later): set up
     now (lock the stack first if it is open; `foundation.py questions` and `set`, then
     `skeleton.py questions` and `set` unless decided; then stop and hand over to sw-craft, which reserves and
     drafts FEAT-000 and the skeletons; forge plans them first), decline (`foundation.py set --decline`), or not now (`forge.py scope …
     --foundation-later`).
   - **One session, just in time** (`plan_size`, no question): `whole` when every task is free
     and fits one session (`FEAT-NNN.plan.md`, `covers: all`); else `session`: write only `next`
     (`FEAT-NNN--session-N.plan.md`), the free tasks; the next session may be planned while
     this one is built, when its tasks do not build on it. `wait`: every not-started task waits
     for an open one. `split`: one task alone passes the `session` budget, back to sw-craft. The
     person's command wins ("plan TASK-001-2"). A task is in at most one plan (lint L-051).
4. `graph.py context FEAT-NNN`; read only the listed files, the diagram and every local visual.
   Read code roots read-only to check a claim; never write there. Existing root docs or plans
   not linked yet → sw-craft's repository-context procedure, never an automatic import. Ask
   with evidence and options for a missing decision; plan only independent work meanwhile.
5. Plan from `assets/plan.md` (`references/plan-detail.md`): the feature's first plan holds
   the header once (Context, Contract, Feature DoD, Verify); a later session plan holds only
   its task sections. Then **one section per task**
   (`### TASK-NNN-k`): exact files (`<path from the repository root> (new|changed)`; a new file
   only when its parent folder exists under a registered code root, else stop and ask), the
   change concretely enough to apply without judgement, and the tests that prove it. Never copy the task's Do,
   Done when or Stop and ask if, or the criteria: the prompt joins them. Two tasks changing one
   file depend on each other. A claim about code needs a `path:line` anchor, else `UNKNOWN`.
   **Feature DoD** gets the `Design review:` line when the feature has screens and the owner named
   a design skill (`references/plan-detail.md`); the plan check prints it.
   **Verify** names format, lint, test, coverage (with its floor) and the gate; when the
   foundation chose end-to-end tests, also `E2E: \`make e2e\``, and each criterion that is a user
   or API flow gets an e2e test in its task's Tests line.
6. Tasks as sw-craft wrote them are the contract: never re-number, re-scope or re-layer. Set
   each task's `Status: planned` as its section is written (`scripts/forge.py plan`). A task
   that touches more files than the `session` budget (small 4, medium 8, large 15) is not
   planned as is: ask the BA to split it in sw-craft. Then run `scripts/tasks.py --feat FEAT-NNN
   --mark-ready`; it refuses until the plan exists, and the prompts below need it.
7. `_shared/scripts/finish.py` writes the prompts (`scripts/task_prompts.py`): `SESSION-n.md`
   files packed by the `session` budget, each criterion, rule and choice once per
   session, with one Start and one End command (`references/task-prompts.md`). Never edit them.
8. Status follows the tasks (`_shared/references/status-map.md`): a plan is `ready` once every
   task it covers is planned; the feature is `in-development` once a task starts, and `done` only
   when every task is `done`, every criterion has evidence and `forge.py verify` recorded the
   whole gate. Never edit these by hand.

**Re-plan.** A plan whose tasks changed is stale (`chain.py status`): rewrite it from the
tasks as a new plan. That is how an in-place change reaches the plan
(`_shared/references/chain.md`, Changes). It is allowed only while the feature is untouched:
no task of it started.
A nested CR (a change to touched features) has its own tasks and plan
(`work/<group>/FEAT-NNN/changes/CR-NNN/`). In order: `chain.py draft FEAT-NNN --cr CR-NNN --layer
plan`, fill it (after its tasks changed: `chain.py stamp FEAT-NNN --cr CR-NNN`), `forge.py plan
--feat FEAT-NNN --cr CR-NNN`, `task_prompts.py --cr CR-NNN`, `session start|end CR-NNN/1`. The
features' own plans and evidence stay.
Decisions made while planning: record a DEC on the feature and send the change up the chain
(feature, tasks, then this plan; `chain.py apply DEC-NNN --to FEAT-NNN --layer plan`).
`chain.py status` shows nothing stale or pending before prompts are handed over.

## Status loop

    scripts/forge.py session start FEAT-001/1
    scripts/forge.py session end FEAT-001/1 --check format=0 --check lint=0 --check test=0 \
        --evidence "make test: 42 passed, exit 0" [--dod] [--blocked TASK-001-2 --reason "…"]
    scripts/forge.py status TASK-001-1 in-progress
    scripts/forge.py status TASK-001-1 done --check format=0 --check lint=0 --check test=0 \
        --evidence "make test: 42 passed, exit 0"
    scripts/forge.py status TASK-001-1 blocked --reason "BR-001 undefined for tiers above 3"
    scripts/forge.py verify --feat FEAT-001 --check format=0 --check lint=0 --check test=0 \
        --check coverage=0 --check gate=0 [--check e2e=0] --dod --evidence "make check: green"
    scripts/forge.py preview --feat FEAT-001
    scripts/forge.py concern TASK-001-2 --kind cache --title "Rates read per row" \
        --evidence "list 1.8 s p95, 40 queries" [--absorbed "<what changed>" | --block]

`session` moves every task of one `SESSION-n.md`; its last run of a feature also verifies it.
`status` moves one task, for work outside a session.

`blocked` needs a reason from outside the work: a missing remote, credential, decision or
answer (a question goes to sw-craft as a Q), or an open technical concern (`concern --block`).
It frees its claim and lets dependants build on the rest. But the feature is not done, and
cannot be verified, until the task is: unblock it with `status TASK-… in-progress` once the
reason is gone. A task's own `Depends on` stays strict: a task never starts on a blocked one.

`done` needs evidence and, with a Verify section, exit 0 for each task-level check it names
(format, lint, test). In `agents` it also needs the named test of each criterion the task
finishes: `--proof "AC-001-1=<test file>::<test name>"` (the End command lists them). Once every task is done, `verify` takes the whole gate (coverage, and
e2e when the plan names it) and `--dod` after each Feature DoD line was checked; only then is
the feature `done`. A task that changes before that clears the record. After it, the feature is
built and does not change in place: a change is a nested CR under the same feature (sw-craft,
`record.py change`).
The builder runs the commands; sw-forge never does.

**Design review** (`_shared/references/design-handoff.md`, The review of the built screens). With
a `Design review:` line in the Feature DoD, `session end` and `verify` hold the feature until the
owner's design skill compared the running screens with the mockups and DESIGN.md. No side is
right in advance. The owner picks what changes, the design changes first through the skill, then
the code, then one re-check. `next` prints each step
(`_shared/scripts/design_handoff.py review --feat FEAT-001` shows it any time). Never pick, keep
or skip for the owner.

**Technical concerns** (`_shared/references/concern.md`). A concern is discussed where it was
raised. One sw-craft postponed or left open holds the plan of every feature it touches
(`chain.py gate plans`), and nothing else: discuss it with the person here, record the DEC and
`record.py concern decide`; `task` or `feature` hands back to sw-craft. A concern the builder
raised is discussed here, never sent to the BA as a question (the BA sees it as information
only). The builder records what it finds with `forge.py concern`. It may fix alone only inside
the task in progress, when no criterion, stack item or file outside the plan changes
(`--absorbed`); the next finish lists the fix for the owner. Anything bigger stays open for a
person: carry on with the task when you can, else `--block` it and go on with other tasks. A decided concern returns as technical
tasks (`Traces to: TC-NNN`) to plan like any other, or as a technical feature.

**See it now.** When `verify` makes the feature `done`, its output carries `see_it`: ask the
person "FEAT-001 is built. Do you want to see it now?". On a yes, start its `command` in its
`cwd` in the background, wait until it listens, give the address and how to stop it; never
against production or real data. No command known → ask once how the app starts in
development and save it (`_shared/scripts/foundation.py set --dev "<command>" --dev-url
<address>`). `forge.py preview --feat FEAT-NNN` gives the same answer any time later.

**Review, the optional last check.** `session end` names it under `next`: when a skill, agent
or command you already have does code review or security review, ask the person whether to run
it on the changes; none installed, skip in silence. Nothing is scanned,
installed or run without a yes. Make accepted fixes inside the session's files and run the
tests (and the gate) again; anything larger is a change request or a Q record.

## Stop when

Feature not accepted; tasks stale or unconfirmed; the foundation or a skeleton its layers need
not built; a pending DEC or blocking Dev question that names the feature; a planned task with no
plan section; a plan/feature conflict; tasks that break the locked stack; a change request to
apply first; a design gate whose design is not confirmed
(`_shared/references/design-handoff.md`); in-flight work or an existing plan until the person
confirms what to plan; "see it now", the review offer or a design review until the person answers.

## Finish

Run `_shared/scripts/finish.py --skill sw-forge --subject "<FEAT-NNN> plan" --item FEAT-NNN --cwd <project>`
and act on its `handoff.mode` (`_shared/references/handoff.md`).
`finish.py` reports `newly_ready`: name them in the reply. When the last feature of a milestone
is done or settled, offer to show the milestone running. It is an offer only, never a gate for
the next milestone. On `done`: report the targeted code roots, plan and prompts. Implementation
runs one `SESSION-n.md` at a time (each ends by writing the status back), in the order of
`work/<group>/FEAT-NNN/plans/prompts/_order.md`. Then ask `handoff.ask` with its `menu`:
implement now (follow the session prompt here, or hand it to another agent), plan the next
feature, craft the next feature, or later. Hand a problem the feature or tasks own (a criterion
that cannot be built, tasks that contradict the feature) back to sw-craft, never work around it
(`handoff.md`, "Hand back").

## Load only when

| Need | File |
| --- | --- |
| Task field rules, examples | _shared/references/task-format.md |
| Detailed plan sections, Verify, E2E, wording | references/plan-detail.md |
| Stack lock, changes, check | references/stack.md |
| Agent prompt layout | references/task-prompts.md |
| Design review of built screens: steps, verdicts, nobody there, no running app | _shared/references/design-handoff.md |
| Scope detection, gate, milestones and waves | references/scope-gate.md |
| Deferred foundation decision; `make dev`, `make e2e` | _shared/references/foundation.md |
| FEAT-000: rules that fit the app, conventions files | _shared/references/conventions.md |
| A technical concern found while building; technical tasks | _shared/references/concern.md |
| Skeleton features: what they hold, why business features wait for them | _shared/references/skeleton.md |
| Groups, milestones, plan coverage (`covers:`), what makes a plan stale, changes | _shared/references/chain.md |
| Several features; how status reaches the console | _shared/references/parallel-writers.md |
| A feature another project builds against (Contract); waiting across projects | _shared/references/projects.md |
| A step above is unclear or a script errors | references/procedure.md |
