# Task format

An epic is the big picture, a feature is one piece of it, and a task says how that piece gets
done **correctly**: the steps, the order, the values and the point where guessing must stop.
A task never says what the code looks like. Files, signatures and commands belong to the plan
(`references/plan-detail.md`).

File: 03-plan/FEAT-001.tasks.md. Front matter holds feat, spec_hash, status (draft or ready)
and assets (the visual references the tasks use).

Each task is a level-three heading followed by labelled lines:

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

    ### TASK-001-2 — [frontend] Show the refund form with its error state
    Traces to: AC-001-2
    Visuals: ASSET-001, diagrams/FEAT-001.flowchart.svg
    Depends on: TASK-001-1
    Do:
      1. Offer the refund form only on a delivered order inside the window.
      2. Above the paid amount, keep the form open and show the error state from ASSET-001.
    Done when: A refund over the paid amount shows the error state drawn in ASSET-001.
    Stop and ask if: ASSET-001 does not show the state an AC needs.

Rules (write for agents: `_shared/references/agent-style.md`):

- Heading: `[layer]` prefix, then a verb-first title with one outcome. A parallel-safe task adds [P]
  at the end of the title.
- Layer: exactly one of backend, frontend, mobile, devops, data, qa, design, docs. A criterion
  that needs more than one layer becomes one task per layer, ordered with Depends on (API
  before the screen that calls it, pipeline before the deploy). Never put two layers in one task.
- Traces to: at least one AC. Add BR or NFR where the rule drives the task.
- Depends on: task IDs or None.
- Visuals: the ASSET IDs (and `diagrams/` paths) of the mockup, Figma link, screenshot or
  diagram the task builds from, copied from the story's UI/UX list. Required on frontend, mobile
  and design tasks when the story lists any visual; optional elsewhere. Done when names the
  state or screen the visual shows. Omit the line when there is nothing to cite.
- Do: the ordered steps that complete the piece, one `1.` line each, in the product's words:
  what must happen, in which order, with which rule or value. A step a reviewer can check
  without reading code. No file, class or library names (the task check refuses a code file
  name here); those go in the plan.
- Done when: copy the observable result of the AC with concrete values.
- Stop and ask if: the condition under which the agent must stop rather than assume.
- Withdrawn tasks stay as ~~TASK-001-3~~ with a reason. Numbers are never reused.
- Every active AC needs at least one task.

## Status

A task's state is its `Status:` line: `not-started` (or no line), `in-progress`, `done`,
`blocked`. Never write it by hand: `scripts/task_status.py set` writes `Status:`, and
`Evidence:` for done or `Blocked because:` for blocked, then moves the plan, story and epic
(`_shared/references/status-map.md`). A done task without Evidence, or an unknown word, fails
the task check.

    Status: done
    Evidence: make test -> 42 passed, exit 0

`Touches:` and `Stack:` are not task fields: the files a task changes are the plan's `Files:`
line and the stack is the plan's Context. A task that still has them fails the task check.
