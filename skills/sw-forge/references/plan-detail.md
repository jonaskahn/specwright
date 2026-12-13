# Implementation plan

`work/<group>/FEAT-NNN/plans/FEAT-NNN.plan.md` is written for a builder agent that starts with nothing. It
must leave no doubt, and it must not make the agent read anything twice. So each fact has one
home, and the plan points at the others by ID:

| Fact | Its one home |
| --- | --- |
| What must happen, in order, and when to stop | the task: `Do`, `Done when`, `Stop and ask if` |
| Acceptance criteria and rules | the feature; the plan names BR/NFR IDs only |
| Which files change, how, and the tests | the plan's task section |
| What the whole feature needs to read, run and reuse | the plan's `## Context`, once |

The prompt (`task-prompts.md`) joins them; nobody copies them by hand.

## Shape

    ## Context

    Approach: A refund service beside the order service; one table, no new dependency.
    Read first: shop-api/src/orders/service.py:40 (service pattern) · shop-api/src/orders/test_service.py:12 (test fixtures)
    Commands: test `python -m unittest` · gate `make check`
    Shared shapes: RefundRequest(id, order_id, amount, status) · RefundWindowClosed(order_id)
    Rules: BR-001, NFR-002

    ## Feature DoD

    - AC-001-1..3 each proven by a named test; `make check` green.
    - No change outside shop-api/src/refunds/ and its tests.

    ## Verify

    Format: `make fmt-check`
    Lint: `make lint`
    Test: `python -m unittest`
    Coverage: `make coverage` · floor 80%
    Gate: `make check`

    ## Open Dev questions

    None — all answered.

    ### TASK-001-1 — [backend] Accept a refund request inside the window

    Files: shop-api/src/refunds/service.py (new) · shop-api/src/refunds/test_service.py (new)
    Change: RefundService.request(order, now) -> RefundRequest; raises RefundWindowClosed.
      Window length read from settings (BR-001), never written in the code.
    Tests: R100 500 USD day 3 → pending 500 · day 15 → RefundWindowClosed, nothing stored ·
      day 14 23:59 shop time → accepted (edge) · unpaid order → refused (negative)

## Sections

- `## Context` — read once per feature. `Approach:` two to four lines. `Read first:` the
  `path:line` anchors to copy or reuse, at most five; `None — new module` when there are none.
  `Commands:` from `stack.py show`. `Shared shapes:` signatures or types more than one task
  uses; a dependent task uses them as written. `Rules:` the BR and NFR IDs that constrain the
  code. Approach, Read first and Commands are required.
- `## Contract` — only when another feature names this one in `needs_contract`
  (`_shared/references/projects.md`): the endpoints, messages, fields, types and errors it calls,
  exactly as this plan builds them. The plan check refuses its absence. Fixed once the plan is
  `ready`; a change is a DEC that the features built against it take in.
- `## Feature DoD` — when the whole feature is done. Not a copy of each task's Done when.
- `## Verify` — required in every new plan: one line each for `Format:`, `Lint:`, `Test:`,
  `Coverage:` (with its `floor N%`) and `Gate:`, the command in backticks from `stack.py show`
  and the foundation, or `None — <reason>` for a check the project lacks (never the Gate).
  A task is done with its Format, Lint and Test at exit 0; the feature after `forge.py verify`
  reports all five and every DoD line (`SKILL.md`, Status loop). A plan already past `draft`
  without this section keeps the older rule.
  When the foundation chose end-to-end tests (`foundation.py set --e2e`), add `E2E: \`make
  e2e\``: each acceptance criterion that is a user or API flow gets an end-to-end test in the
  `Tests:` line of the task that completes the flow (`e2e: <flow> → <what the user sees>`), and
  `forge.py verify` then needs `--check e2e=0`. A feature with no flow (a pure refactor) writes
  `E2E: None — <reason>`. The plan check names a missing line.
- `## Design docs` — required when design documents are on (`foundation.md`) and a planned
  task is frontend, mobile or design: each `docs/design/` file the tasks add or update, with
  the task that does it, or `None — reason`. See `_shared/references/design-docs.md`.
  A UI skeleton built close to the design (`_shared/references/skeleton.md`) reads
  `DESIGN.md`, every component file and the screen files before its first task: the theme
  task maps the tokens, one task per related set of shared components builds them with every
  variant and state, the catalogue task shows them, and the screen tasks lay out each
  placeholder as its screen file says. The task that completes the screens carries the
  mockup comparison in its `Evidence:` (one capture per screen with a mockup, differences with
  their reasons).
- `## Last step` — fixed text, kept as the template has it: every session ends by writing
  the status back. `task_prompts.py` generates the exact commands at the end of each
  `SESSION-n.md` (status per task, which moves the plan and the feature; then `graph.py build`
  for the `INDEX.md` boards), so no plan can leave it out. After it comes the optional
  review: when the coding agent has a code-review or security-review skill or agent
  installed, it asks the person whether to run it on the changes.
- `## Open Dev questions` — `None`, or Q records (`--stage dev`); a blocking one stops forge
  from marking its tasks planned. An answered one becomes `- Q-001 → DEC-004: <answer>`.
- One `### TASK-…` section per task that is `planned` or beyond, in dependency order, with:
  - `Files:` every file created, changed or deleted, `path (new|changed|deleted)`, joined with
    ` · `. A `(new)` file needs a registered code root whose parent folder exists; otherwise
    stop and ask. Two tasks that change one file must depend on each other.
  - `Change:` what changes and its shape (signature, type, field), and how it meets the task's
    Do steps. Not a diff, not code bodies. Indented sub-steps only when the order matters.
  - `Tests:` `input → expected` cases: the task's Done when values, one edge, one negative.

## What a plan leaves out

Copies of acceptance criteria, Done when or Stop and ask if; a test command per task (it is
in Context); a coverage target per task (Verify names the project floor once); line-number
instructions; full code. When a task section grows past about fifteen lines, the task is too
big: split it with the BA.

## Front matter

```yaml
feat: FEAT-NNN
type: plan
status: draft     # ready, in-progress, done follow the tasks (status-map.md)
tasks: [TASK-001-1, TASK-001-2]   # every task section, nothing else
plan_hash: <hash of the feature the plan was written from>
```

`scripts/tasks.py --feat FEAT-NNN` and lint rule L-082 refuse a plan missing a section or a
Context line, a planned task without a complete section, a section for a `not-started` or
gone task, two tasks changing one file without a dependency, and a new file outside a code
root.
