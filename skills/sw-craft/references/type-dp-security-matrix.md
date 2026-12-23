# dp-security-matrix

## Use it for

Who may do what.

## Use another type

Measured amounts → heatmap or a table.

## What the reader sees

One coloured row per role, one column per action. Every cell says Allow, Deny or Unknown with a mark
and the word; a denial is hatched and an unknown is dashed.

## Limits

Nine roles, two focal rows. Past that, split by area of work.

## Input

`columns` are the actions; `permissions` holds one value per column in that order. Write unknown
when nobody has decided, never deny.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "dp-security-matrix",
  "title": "Only finance can decide, and nobody can change an amount",
  "actors": ["Customer", "Reviewer"],
  "nodes": [
    {"id": "n1", "label": "Customer", "spec_ids": ["AC-001-9"], "permissions": ["allow", "allow", "deny", "deny"]},
    {"id": "n2", "label": "Support agent", "spec_ids": [], "permissions": ["deny", "allow", "deny", "deny"]},
    {"id": "n3", "label": "Finance clerk", "spec_ids": ["AC-002-1"], "permissions": ["deny", "allow", "allow", "deny"]},
    {"id": "n4", "label": "Shop system", "spec_ids": ["BR-001"], "permissions": ["deny", "allow", "deny", "allow"]},
    {"id": "n5", "label": "Payment partner", "spec_ids": [], "permissions": ["deny", "unknown", "deny", "deny"]}
  ],
  "columns": ["Ask for a refund", "See the status", "Decide", "Set the amount"]
}
```

## Files

Example page: `assets/dp-security-matrix.html`. Run and check it as `references/style.md` says.
