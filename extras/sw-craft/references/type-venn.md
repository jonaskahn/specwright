# venn

## Use it for

Overlapping membership sets.

## Use another type

Use nested for containment.

## What the reader sees

Circles denote membership, not proportional area. Region counts sit in the circles and the membership table lists every exact intersection.
Meaning comes from labels, shape, relationships and source IDs, not decoration.
Compare the complete source values below the figure before hand-off.

## Limits

At most 3 items, fourteen connections where applicable, two focal source-linked cards.
Split by business boundary rather than shrink labels. The paragraph gate still
refuses fewer than five items and one actor; never invent an actor to bypass it.

## Input

The common contract in references/style.md applies. This complete illustrative
input shows every required field. Source order is retained unless a calendar or
parent relation determines position. Omitted observations must be resolved, not
silently replaced with policy. Unknown fields are rejected.

```json
{
  "type": "venn",
  "title": "Refund example \u00b7 venn",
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
      "members": [
        "Request",
        "Decision"
      ]
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "members": [
        "Policy",
        "Decision"
      ]
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "members": [
        "Notice",
        "Decision"
      ]
    }
  ],
  "edges": []
}
```

## Files

Shell: `assets/venn.html`. Run and checks: `style.md`.
