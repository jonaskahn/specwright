# architecture-delta

## Use it for

What a change adds, alters and takes away in the structure.

## Use another type

Only values change → a table.

## What the reader sees

Before and after on two canvases with every part in the same place. The rim tells added (green),
changed (blue) and removed (hatched), and the word under the name says it too. An empty dashed box
holds the place of a part that is not there.

## Limits

Nine parts, fourteen lines, two focal parts. Past that, split where the business splits.

## Input

`status` is added, changed, removed or unchanged. A changed node needs `before_label` and
`after_label`. An edge can say `snapshot`: before, after or both (the default). `changes` lists up
to six changes in plain words, at most 80 characters each.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "architecture-delta",
  "title": "One set of refund rules replaces two copies in the pages",
  "actors": ["Customer", "Reviewer"],
  "nodes": [
    {"id": "n1", "label": "Order page", "spec_ids": ["FEAT-001"], "status": "unchanged"},
    {"id": "n2", "label": "Refund list", "spec_ids": ["FEAT-002"], "status": "unchanged"},
    {"id": "n3", "label": "Decision", "spec_ids": ["BR-001"], "status": "changed", "before_label": "Manual decision", "after_label": "Evidence-backed decision"},
    {"id": "n4", "label": "Rules in the page", "spec_ids": [], "status": "removed"},
    {"id": "n5", "label": "Refund rules", "spec_ids": ["BR-001"], "status": "added"}
  ],
  "edges": [
    {"from": "n1", "to": "n4", "label": "checks", "snapshot": "before"},
    {"from": "n1", "to": "n5", "label": "asks", "snapshot": "after"},
    {"from": "n5", "to": "n3", "label": "amount", "snapshot": "after"},
    {"from": "n4", "to": "n3", "label": "amount", "snapshot": "before"},
    {"from": "n2", "to": "n3", "label": "shows", "snapshot": "both"}
  ],
  "changes": ["Refund rules move out of the page into one module.", "A decision now stores its reason."]
}
```

## Files

Example page: `assets/architecture-delta.html`. Run and check it as `references/style.md` says.
