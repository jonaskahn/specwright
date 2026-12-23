# kanban

## Use it for

Where work stands today, and which column is over its limit.

## Use another type

Release contents → feature-map.

## What the reader sees

One canvas per column with its count and limit. The rim shows who holds the card, a mark and a word
show its state, and a blocked card is hatched.

## Limits

Twelve cards.

## Input

Declare `columns`, and `limits` for those that have one. Each node needs `column`, `owner` and
`state`: queued, doing, waiting, blocked or done.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "kanban",
  "title": "One blocked decision holds the review column above its limit",
  "actors": ["Customer", "Reviewer"],
  "columns": ["To do", "In review", "Done"],
  "limits": {"In review": 2},
  "nodes": [
    {"id": "n1", "label": "Refund one item", "spec_ids": [], "column": "To do", "state": "queued", "owner": "Lan"},
    {"id": "n2", "label": "Send decision mail", "spec_ids": ["FEAT-003"], "column": "To do", "state": "waiting", "owner": "Minh"},
    {"id": "n3", "label": "Decide a refund", "spec_ids": ["FEAT-002"], "column": "In review", "state": "doing", "owner": "Lan"},
    {"id": "n4", "label": "Second request rule", "spec_ids": ["BR-002"], "column": "In review", "state": "blocked", "owner": "Hoa"},
    {"id": "n5", "label": "See refund status", "spec_ids": ["AC-003-1"], "column": "In review", "state": "doing", "owner": "Minh"},
    {"id": "n6", "label": "Request a refund", "spec_ids": ["FEAT-001"], "column": "Done", "state": "done", "owner": "Hoa"}
  ]
}
```

## Files

Example page: `assets/kanban.html`. Run and check it as `references/style.md` says.
