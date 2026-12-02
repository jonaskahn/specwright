# Agent task prompts

`scripts/task_prompts.py --feat FEAT-NNN` (finish.py runs it for ready tasks) writes
`03-plan/prompts/FEAT-NNN/TASK-NNN-k.md` and `_order.md` (dependency order).

Each prompt joins, without rewriting any of them, in this order: Goal · Why this matters · Do ·
Done when · Acceptance criteria (verbatim) · Rules (traced BR/NFR lines) · Context (the plan's,
whole feature) · Plan for this task (Files, Change, Tests) · Design (UI tasks, when the plan has
`## Design docs`) · Stack (layer line from the locked profile, lock hash, forbidden,
needs-approval, conventions) · Inputs (Depends on, Visuals; only when set) · Rules of engagement
(scope, stack only, test command, stop conditions, report format).

- Derived files: never edit; change the story, tasks or plan, then regenerate. Withdrawn
  tasks' prompts are removed on regeneration.
- Refused when tasks are not `ready`, are stale against the story, or the plan lacks a
  complete section for a task (`--draft` overrides for preview; the prompt then says
  "DRAFT: do not start").
- Hand the `SESSION-n.md` files to the implementing agent, one session at a time, in the
  order `_order.md` lists them.

## Why this matters

Every prompt carries the idea's agreed purpose (from the story's `idea:` brief) and the story
Goal, with one instruction: where the task leaves a choice open, choose what serves them; where
the task conflicts with them, stop and ask.

## Sessions

`task_prompts.py` also packs the prompted tasks, in dependency order, into `SESSION-n.md`
files. The budget is the project's `session` setting (`workspace.py governance set session
small|medium|large` = about 4, 8 or 15 files), and a task weighs the number of files in its
plan `Files:` line. A session closes when the next task would pass the budget or bring in a
third layer. So a small feature becomes one session, related tasks share one, and a task over
the budget gets its own session marked OVERSIZED in `_order.md`: split it and regenerate.

A session states the plan's Context once at the top (and the Feature DoD in the last
session), then each task's prompt without the Context and with the purpose stated once. It
tells the agent to finish and test one task before the next. The per-task `TASK-*.md` files
stay the tracking contract.
