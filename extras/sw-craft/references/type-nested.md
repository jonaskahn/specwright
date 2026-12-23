# nested

## Use it for

Containment and bounded scope.

## Use another type

Use tree for non-containment parentage.

## What the reader sees

Opaque enclosing boundaries carry scope; children are visibly inside their parent.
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
  "type": "nested",
  "title": "Refund example \u00b7 nested",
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
      ]
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "parent": "n1"
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "parent": "n1"
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "parent": "n2"
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "parent": "n2"
    }
  ],
  "edges": []
}
```

## Files

Shell: `assets/nested.html`. Run and checks: `style.md`.
