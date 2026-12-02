---
feat: FEAT-001
type: plan
status: draft
tasks: [TASK-001-1]
assets: []
---

## Context

Approach: one refund module beside the order code.
Read first: None — new module
Commands: test `make test` · gate `make check`

## Feature DoD

- AC-001-1 proven by a test; `make check` green.

## Open Dev questions

None

### TASK-001-1 — [backend] Record an eligible request

Files: src/refund.py (changed)
Change: record a pending request for an order inside the window.
Tests: order paid day 3 → one pending request · day 15 → refused
