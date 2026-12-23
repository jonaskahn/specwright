# gantt

## Use it for

Work with a start and an end.

## Use another type

Single dates → timeline.

## What the reader sees

Bars on week or month bands, coloured by who does the work. The dates are written on the bar or
beside it.

## Limits

Nine parts, two focal parts. Past that, split where the business splits.

## Input

`start` and `end` as YYYY-MM-DD, both included. Name the `actor` when more than one party works on
the plan.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "gantt",
  "title": "Customers can ask in week 1; the whole refund story ships in week 4",
  "actors": ["Shop", "Finance"],
  "nodes": [
    {"id": "n1", "label": "Agree the policy", "spec_ids": ["BR-001"], "start": "2026-11-02", "end": "2026-11-04", "actor": "Finance"},
    {"id": "n2", "label": "Request a refund", "spec_ids": ["FEAT-001"], "start": "2026-11-04", "end": "2026-11-10", "actor": "Shop"},
    {"id": "n3", "label": "Decide a refund", "spec_ids": ["FEAT-002"], "start": "2026-11-10", "end": "2026-11-17", "actor": "Shop"},
    {"id": "n4", "label": "See refund status", "spec_ids": ["FEAT-003"], "start": "2026-11-16", "end": "2026-11-20", "actor": "Shop"},
    {"id": "n5", "label": "Trial with real requests", "spec_ids": [], "start": "2026-11-23", "end": "2026-11-27", "actor": "Finance"}
  ]
}
```

## Files

Example page: `assets/gantt.html`. Run and check it as `references/style.md` says.
