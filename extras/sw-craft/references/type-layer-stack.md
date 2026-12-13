# layer-stack

## Best for

Ordered responsibility layers.

## Not this type

Use process for chronology.

## Layout and meaning

Layers are stacked in supplied order, each with its named responsibility.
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
  "type": "layer-stack",
  "title": "Refund example \u00b7 layer-stack",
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
      "responsibility": "Record evidence"
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "responsibility": "Record evidence"
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "responsibility": "Record evidence"
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "responsibility": "Record evidence"
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "responsibility": "Record evidence"
    }
  ],
  "edges": []
}
```

## Output

Shell: `assets/layer-stack.html`. Run and checks: `style.md`.
