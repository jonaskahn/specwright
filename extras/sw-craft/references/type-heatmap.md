# heatmap

## Best for

A bounded row/column intensity matrix.

## Not this type

Use DP security matrix for permissions.

## Layout and meaning

Every cell shows its numeric value; category names and source values remain readable without colour.
Meaning comes from labels, shape, relationships and source IDs, not decoration.
Compare the complete source values below the figure before hand-off.

## Complexity budget

At most 9 items, fourteen connections where applicable, two focal source-linked cards.
Split by business boundary rather than shrink labels. The paragraph gate still
refuses fewer than five items and one actor; never invent an actor to bypass it.

## JSON additions

The common contract in references/style.md applies. This complete illustrative
input shows every required field. Source order is retained unless a calendar or
parent relation determines position. Omitted observations must be resolved, not
silently replaced with policy. Unknown fields are rejected.

```json
{
  "type": "heatmap",
  "title": "Refund example \u00b7 heatmap",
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
      "row": "Read",
      "column": "Policy",
      "value": 1
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "row": "Review",
      "column": "Draft",
      "value": 2
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "row": "Read",
      "column": "Evidence",
      "value": 3
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "row": "Review",
      "column": "Policy",
      "value": 4
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "row": "Read",
      "column": "Draft",
      "value": 5
    }
  ],
  "edges": [],
  "unit": "Illustrative cases",
  "columns": [
    "Policy",
    "Draft",
    "Evidence"
  ],
  "rows": [
    "Read",
    "Review"
  ]
}
```

## Output

Shell: `assets/heatmap.html`. Run and checks: `style.md`.
