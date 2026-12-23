# architecture

## Use it for

The parts of a system, the zones they live in and who calls whom.

## Use another type

Machines and copies → deployment.

## What the reader sees

One coloured area per zone, stores drawn as drums, and a verb on every line.

## Limits

Nine parts, fourteen lines, two focal parts. Past that, split where the business splits.

## Input

Declare `zones`; each node names its `zone` and its `kind`. A kind that says table, database or
store is drawn as a drum.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "architecture",
  "title": "Both pages go through one set of refund rules; neither writes the table itself",
  "actors": ["Customer", "Reviewer"],
  "zones": ["Customer", "Finance", "Shop app", "Storage"],
  "nodes": [
    {"id": "n1", "label": "Customer", "spec_ids": [], "zone": "Customer", "kind": "Person"},
    {"id": "n2", "label": "Finance clerk", "spec_ids": [], "zone": "Finance", "kind": "Person"},
    {"id": "n3", "label": "Order page", "spec_ids": ["FEAT-001"], "zone": "Shop app", "kind": "Web page"},
    {"id": "n4", "label": "Refund list", "spec_ids": ["FEAT-002"], "zone": "Shop app", "kind": "Web page"},
    {"id": "n5", "label": "Refund rules", "spec_ids": ["BR-001"], "zone": "Shop app", "kind": "Module"},
    {"id": "n6", "label": "Orders", "spec_ids": [], "zone": "Storage", "kind": "Database table"},
    {"id": "n7", "label": "Refund requests", "spec_ids": ["BR-002"], "zone": "Storage", "kind": "Database table"}
  ],
  "edges": [
    {"from": "n1", "to": "n3", "label": "asks"},
    {"from": "n2", "to": "n4", "label": "decides"},
    {"from": "n3", "to": "n5", "label": "checks"},
    {"from": "n4", "to": "n5", "label": "records"},
    {"from": "n5", "to": "n6", "label": "reads"},
    {"from": "n5", "to": "n7", "label": "writes"}
  ]
}
```

## Files

Example page: `assets/architecture.html`. Run and check it as `references/style.md` says.
