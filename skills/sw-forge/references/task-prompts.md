# Agent session prompts

`scripts/task_prompts.py --feat FEAT-NNN` (finish.py runs it for ready tasks) writes
`work/<group>/FEAT-NNN/plans/prompts/SESSION-n.md` and `_order.md` (dependency order). Only
`planned` and `in-progress` tasks get into a session: plans come one session at a time, so a
`not-started` task is listed under "Not planned yet" and a `done` one under "Built", with no
prompt. Only the session that leaves nothing to plan after it is the feature's last.

## What a session holds

In this order, and each fact once:

| Part | Comes from |
| --- | --- |
| Start and End command, and how to report a stuck task | generated (`forge.py session`) |
| Why it is built, one or two sentences | the feature's `recap.brief`, else its Goal |
| Rules | every BR/NFR a task traces to or a criterion names (in `agents` also each rule nothing names, with a warning: `_shared/references/audience.md`), the owner's choices, the decisions and edge cases, answered questions |
| Acceptance criteria | the ones the session's tasks trace to, word for word |
| Screen | the feature's UI/UX section, when it has one |
| Build | the plan's Context, contracts, stack line, conventions, files not to restructure |
| One part per task | its plan section (Files, Change, Tests), then Do, Done when and Stop and ask if |
| Done when | the plan's Verify commands; the Feature DoD in the last session only, the design review with the command that starts it |

An agent builds from this file alone. When something needed is not in it, the feature or the
plan misses it: fix it there and generate again.

## Start and end

`forge.py session start FEAT-NNN/<n>` notes the work and moves each task that can start to
in-progress. `forge.py session end FEAT-NNN/<n>` writes them back in order: done with the checks
and evidence (in `agents` also one `--proof "AC-…=<test file>::<test name>"` per criterion it
finishes, each found in its file before anything is written), or `--blocked TASK --reason "…"`; `--done TASK…` when only some are finished. Run
it again after a fix; a task already done stays as it is.

The last session's End also carries the whole gate and `--dod`, and verifies the feature. The
command prints under `next` what is still missing, the question that offers to see the feature
(`../SKILL.md`, See it now) and the optional review: only when the agent already has a reviewer,
and only after a yes.

Contracts: the feature's own `## Contract` (kept exact) and each `needs_contract` feature's,
word for word, with "call exactly this, never its code" (`_shared/references/projects.md`).

## Rules

- Derived files: never edit. Change the feature, tasks or plan, then regenerate.
- Refused when tasks are not `ready`, are stale against the feature, or a planned task has no
  plan section. `--draft` overrides for preview; each task then says "DRAFT: do not start".
- Hand one `SESSION-n.md` at a time to the coding agent, in `_order.md` order.

## Packing

Budget: the project's `session` setting (`../sw-start/scripts/workspace.py governance set session
small|medium|large` ≈ 4, 8 or 15 files touched). A session closes when the next task would pass
the budget or bring in a third layer. Planning (`forge.py plan`) refuses a task over the budget
and sends it back to sw-craft to be split. As a safety net, one that still gets through gets
its own session, marked OVERSIZED in `_order.md`: split it with the BA in sw-craft and
regenerate.
