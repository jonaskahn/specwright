# timeline

## Use it for

Events with known dates.

## Use another type

Work that lasts → gantt. Unknown dates → process.

## What the reader sees

Days are spaced by the calendar, on bands for each week or month. A rim shows whose event it is, and
the key above names the owners.

## Limits

Nine parts, two focal parts. Past that, split where the business splits.

## Input

`date` as YYYY-MM-DD. Name the `actor` when more than one party has events.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "timeline",
  "title": "Four weeks from the agreed policy to the first paid refund",
  "actors": ["Shop", "Finance"],
  "nodes": [
    {"id": "n1", "label": "Policy agreed", "spec_ids": ["BR-001"], "date": "2026-11-02", "actor": "Finance"},
    {"id": "n2", "label": "Customers can ask", "spec_ids": ["FEAT-001"], "date": "2026-11-09", "actor": "Shop"},
    {"id": "n3", "label": "Finance can decide", "spec_ids": ["FEAT-002"], "date": "2026-11-13", "actor": "Shop"},
    {"id": "n4", "label": "First decision", "spec_ids": [], "date": "2026-11-16", "actor": "Finance"},
    {"id": "n5", "label": "Status on the order page", "spec_ids": ["FEAT-003"], "date": "2026-11-20", "actor": "Shop"},
    {"id": "n6", "label": "First refund paid", "spec_ids": [], "date": "2026-11-30", "actor": "Finance"}
  ]
}
```

## Files

Example page: `assets/timeline.html`. Run and check it as `references/style.md` says.
