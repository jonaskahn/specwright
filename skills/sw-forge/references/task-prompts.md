# Agent task prompts

`scripts/task_prompts.py --feat FEAT-NNN` (finish.py runs it for ready tasks) writes
`tasks/FEAT-NNN/prompts/TASK-NNN-k.md` and `_order.md` (dependency order). Format-2 plans
(`plan_format: 2`) support partial planning: only tasks that are `planned`-or-beyond get a prompt;
the others stay `not-started` and are listed under "Not planned yet" in `_order.md`. A legacy plan
(no `plan_format` or 1) keeps the all-tasks rule.

Each prompt is self-contained, in this order: Goal · Done when · Acceptance criteria (verbatim)
· Rules (traced BR/NFR lines) · Implementation plan (the task's own plan section) · Stack (layer line, lock hash, forbidden, needs-approval,
conventions) · Inputs (Depends on, Touches, Visuals) · Rules of engagement (scope, stack only,
test command, stop conditions, report format).

- Derived files: never edit; change the story or tasks, then regenerate. Withdrawn tasks'
  prompts are removed on regeneration.
- Refused when tasks are not `ready`, are stale against the story, or have no plan section
  (`--draft` overrides for
  preview; the prompt then says "DRAFT: do not start").
- Hand the `SESSION-n.md` files to the implementing agent, one session at a time, in the
  order `_order.md` lists them.

## Sessions

`task_prompts.py` also packs the prompted tasks, in dependency order, into `SESSION-n.md`
files. The budget is the project's `session` setting (`workspace.py governance set session
small|medium|large` = about 4, 8 or 15 files touched). A session closes when the next task
would pass the budget or bring in a third layer. So a small feature becomes one session,
related tasks share one, and a task over the budget gets its own session marked OVERSIZED in
`_order.md`: split it in the tasks file (with the BA) and regenerate. Each session lists the
tasks it covers, keeps every task's full prompt, and tells the agent to finish and test one
task before the next. The per-task `TASK-*.md` files stay the tracking contract.
