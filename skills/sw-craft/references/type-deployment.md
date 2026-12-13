# deployment

## Best for

Hosts, zones and replicas.

## Not this type

Use architecture for conceptual components.

## Layout and meaning

Placement cards name hosts, trust zones and replica counts.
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
  "type": "deployment",
  "title": "Refund example \u00b7 deployment",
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
      "host": "Approved local host",
      "zone": "Internal",
      "replicas": 1
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "host": "Approved local host",
      "zone": "Internal",
      "replicas": 1
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "host": "Approved local host",
      "zone": "Internal",
      "replicas": 1
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "host": "Approved local host",
      "zone": "Internal",
      "replicas": 1
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "host": "Approved local host",
      "zone": "Internal",
      "replicas": 1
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

Shell: `assets/deployment.html`. Run and checks: `style.md`.
