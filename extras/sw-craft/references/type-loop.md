# loop

## Best for

A reinforcing closed feedback cycle.

## Not this type

Use state for legal lifecycle events.

## Layout and meaning

One connected cycle of arcs feeds back into its starting point; numerals inside the stages give their order.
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
  "type": "loop",
  "title": "Refund example \u00b7 loop",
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
      "spec_ids": []
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": []
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": []
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": []
    }
  ],
  "edges": [
    {
      "from": "n1",
      "to": "n2",
      "label": "feedback"
    },
    {
      "from": "n2",
      "to": "n3",
      "label": "feedback"
    },
    {
      "from": "n3",
      "to": "n4",
      "label": "feedback"
    },
    {
      "from": "n4",
      "to": "n5",
      "label": "feedback"
    },
    {
      "from": "n5",
      "to": "n1",
      "label": "feedback"
    }
  ]
}
```

## Output

Shell: `assets/loop.html`. Run and checks: `style.md`.
