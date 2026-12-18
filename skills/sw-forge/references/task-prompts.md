# Agent session prompts

`scripts/task_prompts.py --feat FEAT-NNN` (finish.py runs it for ready tasks) writes
`work/<group>/FEAT-NNN/plans/prompts/SESSION-n.md` and `_order.md` (dependency order). Only
`planned` and `in-progress` tasks get into a session: plans come one session at a time, so a
`not-started` task is listed under "Not planned yet" and a `done` one under "Built", with no
prompt. Only the session that leaves nothing to plan after it is the feature's last.

## What a session holds

First: the generated **First step** (status first and last, `_shared/references/kernel.md`).
`agents.py working <its tasks>` notes the start. One `forge.py status <task> in-progress` line
per task runs right before that task starts. `forge.py status … done` refuses a task that never
went in-progress. Each task also ends with a "Status first" reminder line.

Once per session: Context (the plan's, with contracts) · Acceptance criteria the session's tasks
trace to (verbatim, each once) · Rules (traced BR/NFR lines, each once) · Answered questions ·
Stack (one line per layer, lock hash, forbidden, needs-approval, conventions) · Design (UI
layers with design docs) · Existing code · Rules of engagement · Feature DoD (last session only).

Per task: Meets (its traces) · Do · Done when (only when present) · its plan section (Files,
Change, Tests) · Depends on, Visuals · Stop and ask if.

Last: the generated **Last step**. One `forge.py status <task> done --evidence "…"` line per
task (or `blocked --reason`), then `graph.py build` and `agents.py done <its tasks>`. The report
ends with the feature board's `State:` and `Next:` lines. The agent runs the commands; it never
edits those files by hand. A session is not finished until the status is written back.

- With a `## Verify` section in the plan, each status line carries `--check <name>=<exit>`. The
  **last** session ends with the whole gate (coverage, and `make e2e` when the plan names
  `E2E:`) and `forge.py verify --feat … --dod`, then asks whether to see the feature now
  (`see_it`; `../SKILL.md`, See it now).
- Every session ends with an **optional review**: if the coding agent has a code-review or
  security-review skill, agent or command installed, it asks the person whether to run it.
  None installed: it skips the step in silence. Never installed or run without a yes.
- Contracts: the feature's own `## Contract` (kept exact) and each `needs_contract` feature's,
  word for word, with "call exactly this, never its code" (`_shared/references/projects.md`).

## Rules

- Derived files: never edit. Change the feature, tasks or plan, then regenerate.
- Refused when tasks are not `ready`, are stale against the feature, or a planned task has no
  plan section. `--draft` overrides for preview; each task then says "DRAFT: do not start".
- Hand one `SESSION-n.md` at a time to the coding agent, in `_order.md` order.

## Packing

Budget: the project's `session` setting (`workspace.py governance set session
small|medium|large` ≈ 4, 8 or 15 files touched). A session closes when the next task would pass
the budget or bring in a third layer. Planning (`forge.py plan`) refuses a task over the budget
and sends it back to sw-craft to be split. As a safety net, one that still gets through gets
its own session, marked OVERSIZED in `_order.md`: split it with the BA in sw-craft and
regenerate.
