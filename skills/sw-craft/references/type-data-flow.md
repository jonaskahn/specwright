# data-flow

## Best for

Payloads moving across roles.

## Not this type

Use swimlane for non-data handoffs.

## Layout and meaning

Each step names its lane and payload. Connectors explain movement, not approval.
Meaning comes from labels, shape, relationships and source IDs, not decoration.
Compare the complete source values below the figure before hand-off.

## Complexity budget

At most 9 items, fourteen connections where applicable, two focal source-linked cards.
Split by business boundary rather than shrink labels. The paragraph gate still
refuses fewer than five items and one actor; never invent an actor to bypass it.

## JSON additions

Common contract: references/style.md. The input below is illustrative and shows every
required field. Source order is kept unless a calendar or parent relation sets position.
Resolve omitted observations; never replace them with policy. Unknown fields are rejected.

```json
{
  "type": "data-flow",
  "title": "Refund example \u00b7 data-flow",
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
      "lane": "Operations",
      "payload": "Refund record"
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "lane": "Operations",
      "payload": "Refund record"
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "lane": "Operations",
      "payload": "Refund record"
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "lane": "Operations",
      "payload": "Refund record"
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "lane": "Operations",
      "payload": "Refund record"
    }
  ],
  "edges": [
    {
      "from": "n1",
      "to": "n2",
      "label": "supplies evidence"
    },
    {
      "from": "n2",
      "to": "n3",
      "label": "supplies evidence"
    },
    {
      "from": "n3",
      "to": "n4",
      "label": "supplies evidence"
    },
    {
      "from": "n4",
      "to": "n5",
      "label": "supplies evidence"
    }
  ]
}
```

## Output

Shell: `assets/data-flow.html`. Run and checks: `style.md`.
