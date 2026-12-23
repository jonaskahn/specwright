# state

## Use it for

The life of one object: its states and what moves it on.

## Use another type

Steps that people do → flowchart. Messages between parties → sequence.

## What the reader sees

A dot starts it, a ringed dot ends it. Lines read event [guard] / action, a line back is dashed.
When states name who holds the object, their areas form the ground; a refused state has the hatched
rim.

## Limits

Nine states, twice as many transitions.

## Input

The first node is where it starts and the last is where it ends. When every state can fail the same
way, say so in the text once instead of drawing the same arrow from each.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "state",
  "title": "Finance decides once; an approved refund ends when it is paid",
  "actors": ["Customer", "Finance"],
  "nodes": [
    {"id": "submitted", "label": "Submitted", "spec_ids": ["AC-001-1"], "actor": "Customer"},
    {"id": "pending", "label": "Pending approval", "spec_ids": ["BR-001"], "actor": "Customer"},
    {"id": "rejected", "label": "Rejected", "spec_ids": ["AC-001-3"], "actor": "Finance"},
    {"id": "approved", "label": "Approved", "spec_ids": ["AC-002-2"], "actor": "Finance"},
    {"id": "paid", "label": "Paid", "spec_ids": [], "actor": "Finance"}
  ],
  "edges": [
    {"from": "submitted", "to": "pending", "label": "send [day 0 to 14] / fix amount"},
    {"from": "pending", "to": "approved", "label": "approve / record who"},
    {"from": "pending", "to": "rejected", "label": "reject [reason given]"},
    {"from": "approved", "to": "paid", "label": "settle / record payment"},
    {"from": "rejected", "to": "pending", "label": "ask once more [day 0 to 14]"}
  ]
}
```

## Files

Example page: `assets/state.html`. Run and check it as `references/style.md` says.
