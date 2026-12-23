# data-flow

## Use it for

Which data goes where, and who holds it on the way.

## Use another type

Handoffs without data → swimlane.

## What the reader sees

One area per holder; a line that crosses an edge is data that leaves its owner. The payload stands
under each name.

## Limits

Nine parts, fourteen lines, two focal parts. Past that, split where the business splits.

## Input

`lane` is the holder and `payload` is what is kept there. A line shows movement, never permission.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "data-flow",
  "title": "Card data never leaves the bank; the shop only keeps a reference",
  "actors": ["Customer", "Reviewer"],
  "nodes": [
    {"id": "n1", "label": "Order page", "spec_ids": ["AC-001-1"], "lane": "Shop", "payload": "Order number, day"},
    {"id": "n2", "label": "Refund rules", "spec_ids": ["BR-001"], "lane": "Shop", "payload": "Amount in VND"},
    {"id": "n3", "label": "Refund list", "spec_ids": ["AC-002-1"], "lane": "Finance", "payload": "Decision, reason"},
    {"id": "n4", "label": "Payment", "spec_ids": [], "lane": "Bank", "payload": "Amount, reference"},
    {"id": "n5", "label": "Request table", "spec_ids": ["BR-002"], "lane": "Shop", "payload": "Status, reference"}
  ],
  "edges": [
    {"from": "n1", "to": "n2", "label": "request"},
    {"from": "n2", "to": "n3", "label": "pending request"},
    {"from": "n3", "to": "n4", "label": "approved amount"},
    {"from": "n4", "to": "n5", "label": "bank reference"},
    {"from": "n3", "to": "n5", "label": "rejection"}
  ]
}
```

## Files

Example page: `assets/data-flow.html`. Run and check it as `references/style.md` says.
