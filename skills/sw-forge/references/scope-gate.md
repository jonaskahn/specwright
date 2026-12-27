# Scope gate

`forge.py scope` is the first read-only action. It detects saved state, recommends a scope, and
returns one gate. It never writes a feature, task, plan or prompt.

## Run

```sh
scripts/forge.py scope                      # every eligible feature in the scope
scripts/forge.py scope --feat FEAT-001       # one feature
scripts/forge.py scope --task TASK-001-1     # the feature owning one task
scripts/forge.py scope --group refunds       # every feature of one group
scripts/forge.py scope --all                 # every active feature in the scope
```

Add `--cwd <project>` and, in a program, `--scope <SCOPE>`.

## Gate table

| Gate | When | Do |
| --- | --- | --- |
| `stop` | Nothing eligible: no current approval, stale tasks, a blocking question, no tasks, a dependency not done yet, or every free task taken by someone else | Show each `why_not` with options, and `nothing_ready` when nothing at all is ready: who builds what (`building`) and what waits. Ask for the missing input, route to sw-craft, name what must be finished first, or offer a take-over (asked to the person who holds it). Write no plan and no code. |
| `change` | No feature is eligible, and a change request of built work waits for its plan or its build (`changes`) | Say its `next`, then plan or build it: `forge.py plan` with its `command`, `task_prompts.py --cr`, `forge.py session start CR-NNN/1`. `changes` lists the open ones with every gate; one still at `accept` or `tasks` goes back to sw-craft. |
| `foundation` | The owner deferred the foundation decision and a selected feature writes code (`foundation.waiting`) | Ask the three `foundation.options` once: set up now, decline, not now (`_shared/references/foundation.md`). Write no plan before the answer. |
| `stack` | A selected feature writes code and the stack is not locked (`stack.decision`: open, deferred or proposed) | Run the stack advisor or lock the proposed stack with `stack.options` (`_shared/references/stack-advisor.md`). Write no plan before it is locked. |
| `confirm` | The selected feature has an `in-progress`/`done` task, an existing plan, or my own open plan | Always ask the in-flight question below before writing, even for a named scope. |
| `menu` | More than one eligible feature, or none named | Show the scope menu below; recommend the next feature. |
| `proceed` | One eligible feature, named, no in-flight work and no plan | Read back `FEAT-NNN (feature) — title`, then plan. |

A group selection with only one eligible feature is `proceed`. A task selection is always
`proceed` or `confirm`, never a whole-scope menu.

## Scope menu

Offer these choices in one question:

1. **Next feature (recommended)** — `FEAT-001 (4 tasks)`. Also ready: FEAT-004, FEAT-005
   (`ready`). FEAT-002 waits on FEAT-001. FEAT-003: TASK-003-1 taken by minh via codex.
2. **Another feature** — list eligible `FEAT-NNN (feature) — title` choices.
3. **One task** — list `TASK-NNN-n — title`, with any unplanned prerequisites.

## Plan scope

Each selected feature carries `plan_size` (mode, why, `next` and `plans`). It is not a
question: plan one session at a time.

    FEAT-003: 7 tasks touch about 19 files, more than one session (8); about 3 sessions:
    plan only the next one now (TASK-003-1, TASK-003-2, TASK-003-3)

`plan_size` weighs only the **free** tasks: not-started, with every task they depend on done
or free too. `whole` writes `FEAT-NNN.plan.md` (`covers: all`) when every task is free and fits.
`session` writes only `next` (`FEAT-NNN--session-N.plan.md`, `covers:` its task IDs); `plans`
is a forecast, never written ahead. The next session may be planned while this one is built,
by the same person or another, as long as its tasks do not build on open ones; a task that does
waits (`waiting`), and `wait` means nothing of the feature is free now. A task is covered by at
most one plan; `chain.py status` shows covered/total per feature. The person's command still
wins ("plan FEAT-003 whole", "plan TASK-003-6").

## Claims and take-over

Plans run in parallel, across people, machines and sessions. Nothing locks; the claim is the
task's `Status by:` line ("minh via codex, 2026-12-18T01:00:00Z"):

- `forge.py plan` refuses a task someone else holds, and marks the rest planned with my name
  and agent. Then it commits and pushes the feature's files at once (the checkpoint, with
  `--sync`: when someone pushed first it rebases once on a clean tree and pushes again; a
  clash is undone and reported). Done and blocked are shared the same way. With the
  checkpoint at `commit` or `off` the claim stays on this machine: say so.
- `git pull` before `forge.py scope`, so the claims you read are the team's.
- One person may run many sessions or sub-agents; a claim is the person's, not the session's.
- A dependency still open, or a file another open task also changes, is a warning only
  (`warnings`): the task starts once its dependencies are done; expect a merge on the file.
- Take over another person's task only after that person says yes:
  `forge.py takeover TASK-NNN-N --reason "Minh is on leave, said yes"` shows what would move;
  add `--confirm` to write it. `FEAT-NNN` takes every task of the feature held by others.
  The activity log keeps who took what from whom, and why; the status lines stay as they are.

The recommendation is advice, never a preselected answer. `FEAT-NNN (feature)` is the one feature
concept; artifacts keep the canonical `FEAT` ID. `FEATURE-NNN` is accepted on every command.

## In-flight confirm

Always ask before writing, even after a named request:

When my own plan of the feature is still open (a task planned or in progress, `open-plan`):

> FEAT-001 still has your open plan: TASK-001-1 in-progress; TASK-001-2 planned.
>
> A) Plan the free not-started tasks; keep the open plan as it is (recommended, when some
>    are free).
> B) Re-plan the planned-only tasks; in-progress and done stay frozen.
> C) Leave it; plan the rest once the open plan is built.

When the feature has a plan but none of its tasks is planned or in progress (`in-flight` or
`existing-plan`):

> FEAT-001 already has a plan: TASK-001-1 done; TASK-001-3 not started.
>
> A) Plan only the not-started tasks; keep done work as is (recommended).
> B) Also re-plan the planned-only tasks; in-progress and done stay frozen.
> C) Leave it; do not plan.

`in-progress`, `done` and `blocked` tasks are frozen. A `planned` task is rewritten only when the
person picks the re-plan option.
Never re-number, re-scope or re-layer a BA task.

## Order

`Depends on` means "complete first", for features and for tasks:

- Plan a feature only when every feature it depends on is **done** (all its tasks done with
  evidence) or **settled** (every task done or blocked, at least one done). Other plans, open or
  not, never hold it: plans run in parallel (Claims and take-over). A blocked task holds no
  claim and no feature-level wait, so it never freezes the project; a task that names it in
  `Depends on` still waits. The scope output lists it (`blocked_tasks`) and tells each dependant
  which blocked tasks it builds over (`notes`). The foundation feature counts like any other:
  the **plans** of coding features wait for it until it is done or settled (it never held their
  features or tasks). Documentation-only features (`code: false`) do not wait.
- A pending DEC, a blocking Dev question or a technical concern holds only the plans of the
  features it names or touches (`_shared/references/kernel.md`, Gates; `stop-and-ask.md`).
- The foundation group leads: FEAT-000, then the skeletons (one per app,
  `_shared/references/skeleton.md`, Built first). A business feature's plan waits for the
  skeleton of each app layer its tasks touch, and for every unbuilt skeleton while it has no
  tasks yet. Skeleton and foundation hold plans only, never features or tasks.
- Inside one plan, plan its tasks together in dependency order. A task may depend on a task
  of another feature. A task starts (`forge.py status … in-progress`) only when every task it
  depends on is done, in any feature; the command refuses otherwise.
- The recommendation orders eligible features by milestone (the earliest one with a feature
  not yet done or settled, `milestone` in the scope output), then untouched features before
  ones someone already builds (so two people asking at once spread out), then by `wave` (the
  first wave has no unmet dependency), then by ID. A feature with no milestone comes after
  every milestone. It is advice: the person may plan any eligible feature (`ready`), a later
  milestone's included.

A dependent task uses the `Shared shapes:` its prerequisite's plan Context defines. A dependency
outside the project stays explicit: plan with `UNKNOWN` and save an open Dev question.

Run `finish.py` once after the plan. Planning never runs code automatically.

## Context to read

Before writing a section:

1. `graph.py context FEAT-NNN`; read only the listed feature, rules, records, diagrams and assets.
2. Open every local visual. Carry external links as links; never fetch them.
3. Read the code the tasks will change, in a registered code root, read-only. Record the
   `path:line` anchors, the pattern to follow and the symbols to reuse in Context's
   `Read first:`. No code root means `Read first: None — no registered code root`, and new
   files wait for one.
4. Read prerequisite plans for `Shared shapes:`. Never re-invent a signature.
5. Feed answered Q records and DEC records for the feature into Context's `Rules:` and the
   Open Dev questions section.
