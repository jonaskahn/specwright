---
feat: FEAT-NNN
type: plan
status: draft
tasks: [TASK-NNN-1]
covers: all
plan_hash: <draft hash of the feature the plan was written from>
assets: []
---

## Context

Approach: <two to four lines: how the feature is built, in terms of the code's shape>
Read first: <path:line — what to copy or reuse> · <at most five anchors>
Commands: test `<from stack.py show>` · gate `make check`
Shared shapes: <signatures or types more than one task uses, or None>
Rules: <BR and NFR IDs that constrain the code; the prompt pulls their text>

## Contract

<Only when another feature names this one in `needs_contract`: the endpoints, messages and shapes it calls, exactly as this plan builds them (path, method, fields and types, errors). It is fixed once the plan is ready; a change goes through a DEC. Delete this section otherwise.>

## Feature DoD

- <what is true when every task is done: criteria proven, gate green, nothing else changed>

## Design docs

<UI features with design documents only: each docs/design/ file the tasks add or update and the task that does it, or None with a reason. Delete this section otherwise.>

## Verify

Format: `<format check from stack.py show>`
Lint: `<lint command>`
Test: `<test command>`
Coverage: `<coverage command>` · floor <the project floor>%
Gate: `make check`
E2E: `make e2e`

<Every line from the locked stack and the foundation; `None — <reason>` for a check the project does not have (never the Gate). E2E only when the foundation chose end-to-end tests: then each acceptance criterion that is a user or API flow gets an e2e test in a task's Tests line; delete the E2E line when the project has none. A task is done with its Format, Lint and Test at exit 0; the feature is done after `forge.py verify` reports every check at exit 0 and every Feature DoD line met.>

## Last step

Every session ends by writing the status back: `forge.py status <task> done --check format=0 --check lint=0 --check test=0 --evidence "…"` per task (this moves the plan and the feature), then `graph.py build` so every INDEX.md shows it. The session prompt carries the exact commands; keep this section as it is.

Last check, optional: when the coding agent has a code-review or security-review skill, agent or command installed, it asks the person whether to run it on the changes; with none installed it skips this in silence.

## Open Dev questions

<None, or Q records (`--stage dev`) that must be answered before the tasks they block.>

### TASK-NNN-1 — [<layer>] <the task's title, copied>

Files: <code-root>/<path> (new|changed) · …
Change: <what changes and its shape: signature, type, field; how it meets the task's Do steps>
Tests: <input → expected> · <the task's Done when values> · <one edge> · <one negative>
