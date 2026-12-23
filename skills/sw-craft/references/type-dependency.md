# dependency

## Use it for

What breaks when one part changes.

## Use another type

One parent each → tree.

## What the reader sees

Parts above depend on parts below. Each part shows how many depend on it, and a dashed line closes a
circle.

## Limits

Nine parts, fourteen lines, two focal parts. Past that, split where the business splits.

## Input

The edge goes from the part that needs to the part that is needed. `version` is optional.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "dependency",
  "title": "Refund rules is the one part that everything waits for",
  "actors": ["Customer", "Reviewer"],
  "nodes": [
    {"id": "n1", "label": "Refund rules", "spec_ids": ["BR-001"], "version": "v1.2"},
    {"id": "n2", "label": "Order page", "spec_ids": ["FEAT-001"], "version": "v3.0"},
    {"id": "n3", "label": "Refund list", "spec_ids": ["FEAT-002"], "version": "v1.0"},
    {"id": "n4", "label": "Order store", "spec_ids": [], "version": "v2.4"},
    {"id": "n5", "label": "Shop clock", "spec_ids": [], "version": "v1.0"},
    {"id": "n6", "label": "Status block", "spec_ids": ["FEAT-003"], "version": "v0.9"}
  ],
  "edges": [
    {"from": "n2", "to": "n1", "label": "asks for the amount"},
    {"from": "n3", "to": "n1", "label": "records decisions"},
    {"from": "n6", "to": "n1", "label": "reads the status"},
    {"from": "n1", "to": "n4", "label": "loads orders"},
    {"from": "n1", "to": "n5", "label": "asks the day"}
  ]
}
```

## Files

Example page: `assets/dependency.html`. Run and check it as `references/style.md` says.
