# deployment

## Use it for

Where the parts run, and which network they face.

## Use another type

Parts without machines → architecture.

## What the reader sees

One coloured area per network zone. Each part names its host and the number of copies.

## Limits

Nine parts, fourteen lines, two focal parts. Past that, split where the business splits.

## Input

`host`, `zone` and `replicas` on every node. Draw only what runs or is agreed.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "deployment",
  "title": "Only the web hosts face the internet; the records stay inside",
  "actors": ["Customer", "Reviewer"],
  "nodes": [
    {"id": "n1", "label": "Web front", "spec_ids": [], "host": "edge-1", "zone": "Public web", "replicas": 2},
    {"id": "n2", "label": "Shop app", "spec_ids": ["FEAT-001"], "host": "app-1", "zone": "Shop network", "replicas": 3},
    {"id": "n3", "label": "Refund worker", "spec_ids": ["FEAT-002"], "host": "app-2", "zone": "Shop network", "replicas": 1},
    {"id": "n4", "label": "Orders", "spec_ids": ["BR-002"], "host": "database db-1", "zone": "Data network", "replicas": 2},
    {"id": "n5", "label": "Backups", "spec_ids": [], "host": "storage s-1", "zone": "Data network", "replicas": 1}
  ],
  "edges": [
    {"from": "n1", "to": "n2", "label": "HTTPS"},
    {"from": "n2", "to": "n4", "label": "SQL"},
    {"from": "n3", "to": "n4", "label": "SQL"},
    {"from": "n4", "to": "n5", "label": "nightly copy"},
    {"from": "n2", "to": "n3", "label": "jobs"}
  ]
}
```

## Files

Example page: `assets/deployment.html`. Run and check it as `references/style.md` says.
