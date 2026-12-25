# Implementation plan

`work/<group>/FEAT-NNN/plans/FEAT-NNN.plan.md` (or, for a feature bigger than one session,
`FEAT-NNN--session-N.plan.md`, one per session, written just before it) is written for a
builder agent that starts with nothing. It must leave no doubt and must not make the agent read anything twice. Every
line is terse (`_shared/references/agent-style.md`, Terse lines). So each fact
has one home; the plan points at the others by ID:

| Fact | Its one home |
| --- | --- |
| What must happen, in order, and when to stop | the task: `Do`, `Done when`, `Stop and ask if` |
| Acceptance criteria and rules | the feature; the plan names BR/NFR IDs only |
| Which files change, how, and the tests | the plan's task section |
| What the whole feature needs to read, run and reuse | the first plan's `## Context`, once |

The prompt (`task-prompts.md`) joins them; nobody copies them by hand.

## Shape

    ## Context

    Approach: A refund service beside the order service; one table, no new dependency.
    Read first: shop-api/src/orders/service.py:40 (service pattern) · shop-api/src/orders/test_service.py:12 (test fixtures)
    Commands: test `python -m unittest` · gate `make check`
    Shared shapes: RefundRequest(id, order_id, amount, status) · RefundWindowClosed(order_id)
    Rules: BR-001, NFR-PERF-001

    ## Feature DoD

    - AC-001-1, AC-001-2, AC-001-3 each proven by a named test; `make check` green.
    - No change outside shop-api/src/refunds/ and its tests.

    ## Verify

    Format: `make fmt-check`
    Lint: `make lint`
    Test: `python -m unittest`
    Coverage: `make coverage` · floor 80%
    Gate: `make check`

    ## Open Dev questions

    None — all answered.

    ### TASK-001-1 — [backend] Accept refund request in window

    Files: shop-api/src/refunds/service.py (new) · shop-api/src/refunds/test_service.py (new)
    Change: RefundService.request(order, now) -> RefundRequest; raises RefundWindowClosed.
      Window length read from settings (BR-001), never written in the code.
    Tests: AC-001-1, AC-001-2 · day 14 23:59 shop time accepted (edge) · unpaid order refused
      (negative)

## Sections

The header sections below (Context, Contract, Feature DoD, Design docs, Verify, Open Dev
questions) live once per feature, in its first plan. A later session plan holds only its
front matter and its task sections; the checks and the prompts read the header from the first
plan.

- `## Context` — read once per feature. `Approach:` two to four lines. `Read first:` the
  `path:line` anchors to copy or reuse, at most five; `None — new module` when there are none.
  `Commands:` from `stack.py show`. `Shared shapes:` signatures or types more than one task
  uses; a dependent task uses them as written. `Rules:` the BR and NFR IDs that constrain the
  code. Approach, Read first and Commands are required.
- `## Contract` — only when another feature names this one in `needs_contract`
  (`_shared/references/projects.md`): the endpoints, messages, fields, types and errors it calls,
  exactly as this plan builds them. The plan check refuses its absence. Fixed once the plan is
  `ready`. A change is a DEC that the features built against it take in.
- `## Feature DoD` — when the whole feature is done. Not a copy of each task's Done when.
- `## Verify` — required in every new plan: one line each for `Format:`, `Lint:`, `Test:`,
  `Coverage:` (with its `floor N%`) and `Gate:`, the command in backticks from `stack.py show`
  and the foundation, or `None — <reason>` for a check the project lacks (never the Gate).
  A task is done with its Format, Lint and Test at exit 0; the feature after `forge.py verify`
  reports all five and every DoD line (`SKILL.md`, Status loop). A plan already past `draft`
  without this section keeps the older rule.
  When the foundation chose end-to-end tests (`foundation.py set --e2e`), add `E2E: \`make
  e2e\``: each acceptance criterion that is a user or API flow gets an end-to-end test in the
  `Tests:` line of the task that completes the flow (`e2e: <flow>, user sees <what>`), and
  `forge.py verify` then needs `--check e2e=0`. A feature with no flow (a pure refactor) writes
  `E2E: None — <reason>`. The plan check names a missing line.
  When `docs/architecture.md` has the table "What a change reaches"
  (`_shared/references/skeleton.md`), read it before you write the tasks. For each shared part a task changes, the
  files of its row go in `Read first:` and their tests in the task's `Tests:` line. Add
  `Map: \`skeleton.py map-check --dir .\` · changes the row of <part>`: the task that adds,
  changes or removes a shared part corrects its row in the same change and lists
  `docs/architecture.md` in its `Files:`. `forge.py verify` then needs `--check map=0`. A
  feature that touches no shared part writes `Map: None — <reason>`. A task that adds or
  removes a folder also corrects the folder table of `AGENTS.md`.
- `## Design docs` — required when design documents are on (`foundation.md`) and a planned
  task is frontend, mobile or design: each confirmed design file the tasks copy from the
  project design set into the repository, with the task that does it, or `None — reason`. No
  task draws or changes a design file (`_shared/references/design-handoff.md`).
  A UI skeleton built close to the design (`_shared/references/skeleton.md`) reads
  `DESIGN.md`, and every component and screen file there is, before its first task. The theme
  task maps the tokens. One task per related set of shared components builds them with every
  variant and state. The catalogue task shows them. The screen tasks lay out each placeholder
  as its screen file says. The task that completes the screens carries the mockup comparison
  in its `Evidence:` (one capture per screen with a mockup, differences with their reasons).
  A feature whose design was drawn by a design subagent lists its pictures in `mockups:`;
  the screen tasks read them as references (`_shared/references/design-handoff.md`).
  With a named design skill, the screen tasks build from the skill's own record: the
  feature's `design/handoff.md` (Final Prompt and Build Notes), DESIGN.md's tokens and, when the
  library has them, the screen file for each screen and the component files it lists; name them
  in `Change:` and write no design file. A set that is DESIGN.md alone is complete
  (`_shared/references/design-handoff.md`, design-engine's two editions). The task that completes the screens runs `design_handoff.py brief
  --mode review` through the skill on the built screens and carries the skill's score line in
  its `Evidence:`; a review only reports, so no design file changes.
- `## Open Dev questions` — `None`, or Q records (`--stage dev`); a blocking one stops forge
  from marking its tasks planned. An answered one becomes `- Q-001 answered by DEC-004: <answer>`.
- One `### TASK-…` section per task that is `planned` or beyond, in dependency order, with:
  - `Files:` every file created, changed or deleted, `path (new|changed|deleted)`, joined with
    ` · `. Paths start at the repository root (`shop/orders/refunds.py`). A `(new)` file needs
    a registered code root whose parent folder exists; otherwise stop and ask. Two tasks that change one file must depend on each other.
  - `Change:` what changes and its shape (signature, type, field). Not a diff, not code bodies,
    not a retelling of the task's Do. Indented sub-steps only when the order matters.
  - `Tests:` the AC IDs the task meets (the session prompt carries their text), the Done when
    values if the task has any, one edge, one negative. Never copy a criterion's values.

## What a plan leaves out

Copies of acceptance criteria, Done when or Stop and ask if; status commands
(`task_prompts.py` writes them into every session); a test command per task (Verify has it); a
coverage target per task (Verify names the project floor once); line-number instructions; full
code. A task section past about fifteen lines means the task is too big: split it with the BA.

## Front matter

```yaml
feat: FEAT-NNN
type: plan
status: draft     # ready, in-progress, done follow the tasks (status-map.md)
tasks: [TASK-001-1, TASK-001-2]   # every task section, nothing else
covers: all       # or the task IDs this plan covers, when the feature has several plans
tasks_hash:       # written by tasks.py --mark-ready: hash of the tasks it covers
```

`scripts/tasks.py --feat FEAT-NNN` and lint rule L-082 refuse a plan missing a section or a
Context line, a planned task without a complete section, a section for a `not-started` or
gone task, two tasks changing one file without a dependency, and a new file outside a code
root.
