---
feat: FEAT-NNN
type: plan
status: draft
tasks: [TASK-NNN-1]
covers: all
plan_hash: <draft hash of the story the plan was written from>
assets: []
---

## Context

Approach: <two to four lines: how the feature is built, in terms of the code's shape>
Read first: <path:line — what to copy or reuse> · <at most five anchors>
Commands: test `<from stack.py show>` · gate `make check`
Shared shapes: <signatures or types more than one task uses, or None>
Rules: <BR and NFR IDs that constrain the code; the prompt pulls their text>

## Feature DoD

- <what is true when every task is done: criteria proven, gate green, nothing else changed>

## Design docs

<UI features with design documents only: each docs/design/ file the tasks add or update and the task that does it, or None with a reason. Delete this section otherwise.>

## Last step

Every session ends by writing the status back: `forge.py status <task> done --evidence "…"` per task (this moves the plan and the feature), then `graph.py build` so every INDEX.md shows it. The session prompt carries the exact commands; keep this section as it is.

## Open Dev questions

<None, or Q records (`--stage dev`) that must be answered before the tasks they block.>

### TASK-NNN-1 — [<layer>] <the task's title, copied>

Files: <code-root>/<path> (new|changed) · …
Change: <what changes and its shape: signature, type, field; how it meets the task's Do steps>
Tests: <input → expected> · <the task's Done when values> · <one edge> · <one negative>
