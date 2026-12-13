# Agent task prompts

`scripts/task_prompts.py --feat FEAT-NNN` (finish.py runs it for ready tasks) writes
`work/<group>/FEAT-NNN/plans/prompts/TASK-NNN-k.md` and `_order.md` (dependency order). Only tasks that are
`planned` or beyond get a prompt; the others stay `not-started` and are listed under "Not planned
yet" in `_order.md`.

Each prompt joins, without rewriting, what each file owns, in this order: Goal · Do (the task's
steps) · Done when · Acceptance criteria (verbatim) · Rules (traced BR/NFR lines) · Answered
questions · Context (the plan's, whole feature) · Plan for this task (Files, Change, Tests) ·
Design (UI tasks with design documents) · Stack (layer line, lock hash, forbidden,
needs-approval, conventions) · Existing code · Inputs (Depends on, Visuals) · Rules of
engagement (scope, stack only, test command, stop conditions, report format).

- Derived files: never edit; change the feature or tasks, then regenerate. Withdrawn tasks'
  prompts are removed on regeneration.
- Refused when tasks are not `ready`, are stale against the feature, or have no plan section
  (`--draft` overrides for
  preview; the prompt then says "DRAFT: do not start").
- Hand the `SESSION-n.md` files to the implementing agent, one session at a time, in the
  order `_order.md` lists them.
- Every `SESSION-n.md` ends with a generated **Last step: write the status back**: one
  `forge.py status <task> done --evidence "…"` line per task of the session (or `blocked
  --reason`), which writes the task's `Status:` and `Evidence:` and moves the plan and the
  feature (feature); then `graph.py build`, which rewrites every `INDEX.md`; then the report
  ends with the feature board's `State:` and `Next:` lines. The coding agent runs the
  commands; it never edits those files by hand. A session whose status was not written back
  is not finished, whatever the code looks like.
- With a `## Verify` section in the plan, the last step first lists the task-level checks
  (format, lint, test) to run, and each status line carries `--check <name>=<exit>`; the
  **last** session ends with the whole gate, coverage included (and `make e2e` when the plan
  names `E2E:`), and `forge.py verify --feat … --dod`. The feature is not done before it.
- The last session then asks the person whether to see the feature now (`see_it` in the
  verify output): on a yes the agent starts the app in the dev environment in the background
  and gives the address and how to stop it (`../SKILL.md`, See it now).
- Every session's very last step is an **optional review**: the coding agent looks at the
  skills, agents and commands it has installed; if one does code review or security review it
  asks the person whether to run it on the session's changes (the whole feature's in the last
  session), otherwise it skips the step in silence. Never installed or run without a yes
  (`../SKILL.md`, Review).
- The Context of every prompt carries the contracts: the feature's own `## Contract` (kept
  exact), and the one of each `needs_contract` feature, word for word, with "call exactly
  this, never its code" (`_shared/references/projects.md`).

## Sessions

`task_prompts.py` also packs the prompted tasks, in dependency order, into `SESSION-n.md`
files. The budget is the project's `session` setting (`workspace.py governance set session
small|medium|large` = about 4, 8 or 15 files touched). A session closes when the next task
would pass the budget or bring in a third layer. So a small feature becomes one session,
related tasks share one, and a task over the budget gets its own session marked OVERSIZED in
`_order.md`: split it in the tasks file (with the BA) and regenerate. Each session lists the
tasks it covers and states the plan's Context once at the top (the last session also
carries the Feature DoD); each task's prompt follows without its Context copy. It tells the
agent to finish and test one task before the next. The per-task `TASK-*.md` files stay the tracking contract.
