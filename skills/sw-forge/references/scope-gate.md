# Scope gate

`forge.py scope` is the first read-only action. It detects saved state, recommends a scope, and
returns one gate. It never writes a story, task, plan or prompt.

## Run

```sh
scripts/forge.py scope                      # every eligible feature in the scope
scripts/forge.py scope --feat FEAT-001       # one feature (STORY-001 also accepted)
scripts/forge.py scope --task TASK-001-1     # the feature owning one task
scripts/forge.py scope --group refunds       # every feature of one group
scripts/forge.py scope --all                 # every active feature in the scope
```

Add `--cwd <project>` and, in a program, `--scope <SCOPE>`.

## Gate table

| Gate | When | Do |
| --- | --- | --- |
| `stop` | Nothing eligible: no current approval, stale tasks, a blocking question, no tasks file, a dependency not done yet, or another plan still open | Show each `why_not` with options. Ask for the missing input, route to sw-craft, or name what must be finished first. Write nothing. |
| `foundation` | The owner deferred the foundation decision and a selected feature writes code (`foundation.waiting`) | Ask the three `foundation.options` once: set up now, decline, not now (`_shared/references/foundation.md`). Write no plan before the answer. |
| `stack` | A selected feature writes code and the stack is not locked (`stack.decision`: open, deferred or proposed) | Run the stack advisor or lock the proposed stack with `stack.options` (`_shared/references/stack-advisor.md`). Write no plan before it is locked. |
| `confirm` | The selected feature has an `in-progress`/`done` task or an existing plan | Always ask the in-flight question below before a write, even when the scope was named. |
| `menu` | More than one eligible feature, or none named | Show the scope menu below; recommend the next feature. |
| `proceed` | One eligible feature, named, no in-flight work and no plan | Read back `FEAT-NNN (story) — title`, then plan. |

A group selection with only one eligible feature is `proceed`. A task selection is always
`proceed` or `confirm`, never a whole-scope menu.

## Scope menu

Offer at most four choices in one question:

1. **Next feature (recommended)** — `FEAT-001 (4 tasks)`. Later: FEAT-002 waits on FEAT-001.
2. **Another feature** — list eligible `FEAT-NNN (story) — title` choices.
3. **One task** — list `TASK-NNN-n — title`, with any unplanned prerequisites.

## Plan scope

Each selected feature carries `plan_size` (mode, why, and `plans`: the files it suggests with
what each covers). Show it as a suggestion and ask once before writing:

    FEAT-003: 7 tasks touch about 19 files, more than one session (8).
    Suggested: 3 plans — part-1 covers TASK-003-1, -2, -3 · part-2 covers TASK-003-4, -5 ·
    TASK-003-6 alone. Or: one plan for the whole feature · one plan per task.

The choice is written as `covers:` in each plan's front matter (`all`, or a list of task
IDs). A task is covered by at most one plan; `chain.py status` shows covered/total per feature.

One feature is planned per run; the rest follow once its tasks are done.

The recommendation is advice, never a preselected answer. `FEAT-NNN (story)` is the one feature
concept; artifacts keep the canonical `FEAT` ID. `STORY-NNN` is accepted on every command.

## In-flight confirm

Always ask before writing, even after a named request:

> FEAT-001 is already in flight: TASK-001-1 in-progress; TASK-001-2 planned; plan exists.
>
> A) Plan only the not-started tasks; keep planned and in-progress work as is (recommended).
> B) Also re-plan the planned-only tasks; in-progress and done stay frozen.
> C) Leave it; do not plan.

`in-progress`, `done` and `blocked` tasks are frozen. A `planned` task is rewritten only in B.
Never re-number, re-scope or re-layer a BA task.

## Order

`Depends on` means "complete first", for features and for tasks:

- A feature is planned only when every feature it depends on is **done** (all its tasks done
  with evidence) or **settled** (every task done or blocked, at least one done), and when no
  other plan of the project still has a task that is planned or in progress. A blocked task
  holds neither: nobody can work on it, so it never freezes the project; the scope output
  lists it (`blocked_tasks`) and tells each dependant which blocked tasks it builds over
  (`notes`). The foundation feature counts like any other: the **plans** of coding features
  wait for it until it is done or settled (it never held their stories or tasks);
  documentation-only features (`code: false`) do not.
- A pending DEC or an open Dev question holds only the plan of each feature it names; a
  technical concern only the plans of the features it touches. None holds a sibling.
- Inside one feature, all tasks are planned together in dependency order. A task starts
  (`forge.py status … in-progress`) only when every task it depends on is done; the command
  refuses otherwise.
- The recommendation orders eligible features by milestone (the earliest one with a feature
  not yet done or settled, `milestone` in the scope output), then by `wave` (the first wave has no
  unmet dependency), then by ID. A feature with no milestone comes after every milestone.
  It is advice: the person may plan any eligible feature, a later milestone's included.

A dependent task uses the `Shared shapes:` its prerequisite's plan Context defines. A dependency
outside the project stays explicit: plan with `UNKNOWN` and save an open Dev question.

Run `finish.py` once after the plan. No automatic code execution is part of planning.

## Context to read

Before writing a section:

1. `graph.py context FEAT-NNN`; read only the listed story, rules, records, diagrams and assets.
2. Open every local visual. Carry external links as links; never fetch them.
3. Read the code the tasks will change, in a registered code root, read-only. Record the
   `path:line` anchors, the pattern to follow and the symbols to reuse in Context's
   `Read first:`. No code root means `Read first: None — no registered code root`, and new
   files wait for one.
4. Read prerequisite plans for `Shared shapes:`. Never re-invent a signature.
5. Feed answered Q records and DEC records for the feature into Context's `Rules:` and the
   Open Dev questions section.
