# Task format and ownership

A task says what this piece of work must get right that the feature does not already say.
It cites the feature's criteria and rules by ID and never copies their values, in terse lines
(`agent-style.md`, Terse lines). It never says
what the code looks like: files, signatures and commands belong to the plan
(`sw-forge/references/plan-detail.md`).

Place: the `## Tasks` section at the end of the feature itself, written with the feature. The
section and front matter key `tasks_meta` (`spec_hash`, `status` `draft` or `ready`, `assets`,
confirmation) sit outside the feature's `draft_hash`, so writing or ticking tasks never makes the
feature stale. `chain.py tasks-stamp FEAT-NNN` stamps `spec_hash` once the tasks are written;
`review.py accept` confirms fresh tasks with the feature. A nested CR's tasks sit in
`work/<group>/FEAT-NNN/changes/CR-NNN/`; their IDs continue the feature's numbering.

sw-craft owns the breakdown: IDs, titles, layers, traces, steps, dependencies, visuals, stop
conditions. sw-forge owns progress and evidence; it never re-numbers, re-scopes or re-layers a
task.

## Shape

    ### TASK-001-1 — [backend] Accept refund request in window
    Traces to: AC-001-1, AC-001-2, BR-001
    Depends on: None
    Do: Count days in the shop's time zone.
    Stop and ask if: the order has two partial payments.
    Status: not-started

Field order: Traces to, Depends on, Do, Done when, Visuals, Stop and ask if, Status. Leave out
an optional field with nothing to say. This Shape is the template; there is no asset file.

The cited criteria are the test. The session prompt carries their text once.

## Fields

- Heading: one `[layer]` prefix, then a verb-first title with one outcome. Layers: backend,
  frontend, mobile, devops, data, qa, design, docs (`schema.TASK_LAYERS`). Split by layer, not
  one task per criterion.
- `Traces to:` at least one AC, plus the BR or NFR that drives the task. Every active AC needs a
  task; one task may cover several. A technical task traces to its decided concern (`TC-NNN`,
  `concern.md`) and needs no AC.
- `Depends on:` task IDs, or `None`. It means **must be complete first**, never "related to".
  `forge.py status` refuses to start the task until each named task is done. It may name a task
  of this feature or of any other feature; only those tasks wait, not the whole feature. It
  sets the task's wave (`chain.md`).
  Feature-level order is front matter `depends_on: [FEAT-001]`; use it only for a real "cannot
  start before".
- `Do:` only what the cited AC and BR leave open: an order, a convention, a boundary choice.
  One line, or `1.` steps when order matters. `Do: as AC-001-1` is fine. Product words only:
  the task check refuses a code file name.
- `Done when:` optional. Only for a value no cited AC has. Never restate a criterion.
- `Visuals:` ASSET IDs or diagram paths; required for frontend, mobile and design tasks when
  the feature has a visual.
- `Stop and ask if:` when the coder must stop, not guess.
- `Status:` `not-started`, `planned`, `in-progress`, `done` or `blocked`. New tasks start
  `not-started`. sw-forge sets `planned` once the task's plan section is complete.
- `forge.py status` writes `Evidence:` (for `done`), `Blocked because:` (for `blocked`) and
  `Status by:`; never type them by hand. These progress lines are outside the tasks hash.

`Touches:` and `Stack:` are not task fields (the plan holds files and stack); the task check
refuses them. Withdrawn tasks stay `~~TASK-001-3~~` with a reason; never reuse their numbers.
`sw-forge/scripts/tasks.py` checks coverage and refuses `--mark-ready` until the plan exists. A
plan section exists exactly for each task that is `planned` or beyond. Task progress differs
from the graph's delivery states (`status-map.md`).
