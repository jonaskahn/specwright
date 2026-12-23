# swimlane

## Use it for

A process that changes hands: who does each step, and where the work is passed on.

## Use another type

Ownership does not matter → flowchart. The order of messages matters → sequence.

## What the reader sees

One coloured lane per actor, steps in reading order. A line that enters another lane is a handoff. A
step that ends in a refusal gets the hatched rim.

## Limits

Nine steps, six actors. Past that, split where responsibility changes.

## Input

Every node names its `actor` from the declared `actors`. Edge labels say what is handed over.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "swimlane",
  "title": "Finance decides; the customer never waits for a phone call",
  "actors": ["Customer", "Shop", "Finance"],
  "nodes": [
    {"id": "ask", "label": "Ask for a refund", "spec_ids": ["AC-001-1"], "actor": "Customer"},
    {"id": "amount", "label": "Fix the amount", "spec_ids": ["BR-001"], "actor": "Shop"},
    {"id": "decide", "label": "Decide the request", "spec_ids": ["AC-002-1"], "actor": "Finance"},
    {"id": "pay", "label": "Pay the money back", "spec_ids": [], "actor": "Finance"},
    {"id": "tell", "label": "Show the result", "spec_ids": ["AC-003-1"], "actor": "Shop"},
    {"id": "read", "label": "Read the result", "spec_ids": [], "actor": "Customer"}
  ],
  "edges": [
    {"from": "ask", "to": "amount", "label": "order and day"},
    {"from": "amount", "to": "decide", "label": "pending request"},
    {"from": "decide", "to": "pay", "label": "approved"},
    {"from": "decide", "to": "tell", "label": "rejected, with a reason"},
    {"from": "pay", "to": "tell", "label": "paid"},
    {"from": "tell", "to": "read", "label": "status"}
  ]
}
```

## Files

Example page: `assets/swimlane.html`. Run and check it as `references/style.md` says.
