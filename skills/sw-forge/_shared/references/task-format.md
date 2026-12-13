# Task format and ownership

A group is a piece of work, a feature is one part of it, and a task says how that piece gets
done **correctly**: the steps, the order, the values and the point where guessing must stop.
A task never says what the code looks like. Files, signatures and commands belong to the plan
(`sw-forge/references/plan-detail.md`).

File: `work/<group>/FEAT-NNN/FEAT-NNN.tasks.md`, beside the feature, written in the group's
turn, once every feature of its group is accepted (`chain.md`). Front matter holds `feat`, `spec_hash`,
`status` (`draft` or `ready`) and `assets`. The tasks of a nested CR (`chain.md`, Changes)
sit in their own file in `work/<group>/FEAT-NNN/changes/CR-NNN/`; their IDs continue the feature's
numbering.

sw-craft owns the breakdown: stable IDs, titles, layers, traces, steps, dependencies,
visuals, completion criteria and stop conditions. sw-forge owns progress and evidence;
it never re-numbers, re-scopes or re-layers the BA's tasks.

## Shape

    ### TASK-001-1 — [backend] Accept a refund request inside the window
    Traces to: AC-001-1, BR-001
    Depends on: None
    Do:
      1. Accept only an order that is paid and delivered.
      2. Count calendar days from delivery in the shop's time zone (BR-001: 14 days).
      3. Inside the window, record one pending request for the paid amount; outside, refuse
         and record nothing.
    Done when: Order R100 paid 500 USD, day 3 → one pending request for 500 USD; day 15 →
      refused, nothing recorded.
    Stop and ask if: the order has two partial payments.
    Status: not-started

## Fields

- Heading: one `[layer]` prefix, then a verb-first title with one outcome. Layers are
  backend, frontend, mobile, devops, data, qa, design and docs (`schema.TASK_LAYERS`).
  Split work spanning layers by layer, not one task per acceptance criterion.
- `Traces to:` at least one AC, plus BR or NFR when it drives the task. Every active AC
  needs a task; one task may cover several criteria. A technical task traces to the decided
  concern it answers (`TC-NNN`, `concern.md`) and needs no AC of its own.
- `Depends on:` task IDs, or `None`. It means **must be complete first**, never "related to": the
  task starts only when every task it names is done (`forge.py status` refuses otherwise).
  It may name a task of this feature or of a feature the feature depends on. It also sets the
  task's wave, so parallel writers and coders keep the order (`chain.md`, waves).
  Feature dependencies use feature front matter `depends_on: [FEAT-001]`: the feature is
  planned only when those features are done or settled, and its tasks are written once those
  features have tasks (never for their plans or builds). Use it only for a real "cannot start
  before".
- `Visuals:` ASSET IDs or diagram paths; required for frontend, mobile and design tasks when
  the feature supplies a visual.
- `Do:` the ordered steps that complete the piece, one `1.` line each, in the product's
  words: what must happen, in which order, with which rule or value. A step a reviewer
  can check without reading code. No file, class or library names (the task check refuses a
  code file name here); those go in the plan.
- `Done when:` the criterion's observable result with concrete values, not the full G/W/T.
- `Stop and ask if:` the condition under which the coder must stop rather than guess.
- `Status:` `not-started`, `planned`, `in-progress`, `done` or `blocked`. New tasks start
  `not-started`. sw-forge sets `planned` only when the task's plan section is complete.
- `Evidence:` command and result proving completion, required for `done`.
  `Blocked because:` names the missing input for `blocked`. sw-forge records both with
  `forge.py status`; supplied claims are not independently executed test results.
- `Status by:` who set the status and through which agent (`tuyen via codex, <time>`), written
  by `forge.py plan|status` beside `Status:`; never typed by hand. Like the other progress lines
  it is outside the tasks hash.

`Touches:` and `Stack:` are not task fields: the files a task changes are the plan's `Files:`
line and the stack is the plan's Context. A task that still has them fails the task check.

Withdrawn tasks remain `~~TASK-001-3~~` with a reason. Never reuse their numbers.
`sw-forge/scripts/tasks.py` checks coverage and refuses `--mark-ready` until the plan exists.
A plan section is required exactly for each task that is `planned` or beyond; a section for a
`not-started` task is a finding until forge marks it planned.
Task progress differs from the graph's calculated delivery states; see `status-map.md`.
