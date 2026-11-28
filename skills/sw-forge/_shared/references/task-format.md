# Task format and ownership

File: `tasks/FEAT-NNN/FEAT-NNN.tasks.md`. Front matter holds `feat`, `spec_hash`,
`status` (`draft` or `ready`) and `assets`.

sw-craft owns the breakdown: stable IDs, titles, layers, traces, paths, dependencies,
visuals, completion criteria and stop conditions. sw-forge owns progress and evidence;
it never re-numbers, re-scopes or re-layers the BA's tasks.

## Shape

Each active task is a level-three heading followed by labelled lines:

    ### TASK-001-1 — [backend] Record an eligible refund request
    Traces to: AC-001-1, BR-001
    Stack: python 3.13 · test: python -m unittest
    Touches: shop-api/src/refunds/service.py
    Depends on: None
    Done when: Order R100 paid 500 USD on day 3 yields one pending request for 500 USD.
    Stop and ask if: the refund window is not defined in BR-001.
    Status: not-started

## Fields

- Heading: one `[layer]` prefix, then a verb-first title with one outcome. Layers are
  backend, frontend, mobile, devops, data, qa, design and docs (`schema.TASK_LAYERS`).
  Split work spanning layers by layer, not one task per acceptance criterion.
- `Traces to:` at least one AC, plus BR or NFR when it drives the task. Every active AC
  needs a task; one task may cover several criteria.
- `Stack:` the effective layer profile for code tasks; see sw-forge's stack procedure.
- `Touches:` a path under a registered code root. `new:<path>` is valid only when its
  parent directory already exists under that root. Otherwise use `UNKNOWN`; never
  invent a root or name a path outside registered roots.
- `Visuals:` ASSET IDs or diagram paths; required for frontend, mobile and design tasks
  when the story supplies a visual.
- `Depends on:` task IDs. `None` is legal only when no other task touches the same path.
  Execution readiness waits for dependencies to be done; authoring a task or plan does not.
  Feature and epic dependencies use front matter `depends_on: [FEAT-001]`.
- `Done when:` the criterion's observable result with concrete values, not the full G/W/T.
- `Stop and ask if:` the condition under which the coder must stop rather than guess.
- `Status:` `not-started`, `planned`, `in-progress`, `done` or `blocked`. New tasks start
  `not-started`; missing lines in older files read as that value. sw-forge sets `planned`
  only when the detailed plan section exists.
- `Evidence:` command and result proving completion, required for `done`.
  `Blocked because:` names the missing input for `blocked`. sw-forge records both with
  `forge.py status`; supplied claims are not independently executed test results.

Withdrawn tasks remain `~~TASK-001-3~~` with a reason. Never reuse their numbers.
`sw-forge/scripts/tasks.py` checks coverage and refuses `--mark-ready` until the plan exists.
For a format-2 plan (`plan_format: 2`), a section is required exactly for each task that is
`planned`-or-beyond; `--mark-ready` accepts a partial plan. A section for a `not-started` task is
a finding. Legacy plans (no `plan_format` or 1) require a section for every active task.
Task progress differs from the graph's calculated delivery states; see `status-map.md`.
