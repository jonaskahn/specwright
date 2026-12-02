---
feat: FEAT-001
spec_hash: sha256:0000000000000000000000000000000000000000000000000000000000000000
status: draft
---
## Tasks

### TASK-001-1 — [backend] Record an eligible request
Traces to: AC-001-1
Do:
  1. Record the request when the order is inside the window.
Done when: a pending request exists.
Stop and ask if: the window is unknown.
