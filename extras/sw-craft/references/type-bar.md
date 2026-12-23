# bar

## Use it for

Category amounts or paired comparisons.

## Use another type

Use line for trends.

## What the reader sees

Bars start at zero. Dumbbells compare two supplied values on one shared scale.
Meaning comes from labels, shape, relationships and source IDs, not decoration.
Compare the complete source values below the figure before hand-off.

## Limits

At most 9 items, fourteen connections where applicable, two focal source-linked cards.
Split by business boundary rather than shrink labels. The paragraph gate still
refuses fewer than five items and one actor; never invent an actor to bypass it.

## Input

The common contract in references/style.md applies. This complete illustrative
input shows every required field. Source order is retained unless a calendar or
parent relation determines position. Omitted observations must be resolved, not
silently replaced with policy. Unknown fields are rejected.

```json
{
  "type": "bar",
  "title": "Refund example \u00b7 bar",
  "actors": [
    "Customer",
    "Reviewer"
  ],
  "nodes": [
    {
      "id": "n1",
      "label": "Request",
      "spec_ids": [
        "BR-001"
      ],
      "value": 12
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "value": 24
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "value": 18
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "value": 30
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "value": 16
    }
  ],
  "edges": [],
  "unit": "Illustrative cases"
}
```

## Files

Shell: `assets/bar.html`. Run and checks: `style.md`.

## Avoid

Set variant to dumbbell and provide compare on each node. The solid point is value; the comparison point is explicitly labelled.
