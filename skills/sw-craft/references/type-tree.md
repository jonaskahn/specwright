# tree

## Use it for

How one goal or scope splits into parts.

## Use another type

A part with two parents, or a circle → dependency.

## What the reader sees

The root stands alone and each main branch has its own coloured area, so the eye finds the branch
before the leaf.

## Limits

Nine parts, fourteen lines, two focal parts. Past that, split where the business splits.

## Input

Edges go from parent to child. Every node but the root has exactly one parent.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "tree",
  "title": "The refund goal splits into three features and four criteria",
  "actors": ["Customer", "Reviewer"],
  "nodes": [
    {"id": "n1", "label": "Refunds without a call", "spec_ids": ["BR-001"]},
    {"id": "n2", "label": "Request a refund", "spec_ids": ["FEAT-001"]},
    {"id": "n3", "label": "Decide a refund", "spec_ids": ["FEAT-002"]},
    {"id": "n4", "label": "See refund status", "spec_ids": ["FEAT-003"]},
    {"id": "n5", "label": "Amount by day", "spec_ids": ["AC-001-1"]},
    {"id": "n6", "label": "Refusals say why", "spec_ids": ["AC-001-3"]},
    {"id": "n7", "label": "Approve or reject", "spec_ids": ["AC-002-1"]},
    {"id": "n8", "label": "Latest status", "spec_ids": ["AC-003-1"]}
  ],
  "edges": [
    {"from": "n1", "to": "n2", "label": "needs"},
    {"from": "n1", "to": "n3", "label": "needs"},
    {"from": "n1", "to": "n4", "label": "needs"},
    {"from": "n2", "to": "n5", "label": "covers"},
    {"from": "n2", "to": "n6", "label": "covers"},
    {"from": "n3", "to": "n7", "label": "covers"},
    {"from": "n4", "to": "n8", "label": "covers"}
  ]
}
```

## Files

Example page: `assets/tree.html`. Run and check it as `references/style.md` says.
