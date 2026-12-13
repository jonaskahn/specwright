# dp-integration

## Best for

Integration zones and protocols.

## Not this type

Use deployment for physical hosts.

## Layout and meaning

Zone and protocol annotations identify each integration endpoint.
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
  "type": "dp-integration",
  "title": "Refund example \u00b7 dp-integration",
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
      "zone": "Internal",
      "protocol": "Local record exchange"
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "zone": "Internal",
      "protocol": "Local record exchange"
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "zone": "Internal",
      "protocol": "Local record exchange"
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "zone": "Internal",
      "protocol": "Local record exchange"
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "zone": "Internal",
      "protocol": "Local record exchange"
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

Shell: `assets/dp-integration.html`. Run and checks: `style.md`.
