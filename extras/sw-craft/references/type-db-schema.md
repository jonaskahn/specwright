# db-schema

## Best for

Physical table columns and explicit multiplicity.

## Not this type

Use ER for conceptual entities.

## Layout and meaning

Tables display supplied column declarations and both relationship cardinalities; no SQL is executed.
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
  "type": "db-schema",
  "title": "Refund example \u00b7 db-schema",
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
      "columns": [
        "refund_id UUID PK",
        "status TEXT NOT NULL"
      ]
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "columns": [
        "refund_id UUID PK",
        "status TEXT NOT NULL"
      ]
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "columns": [
        "refund_id UUID PK",
        "status TEXT NOT NULL"
      ]
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "columns": [
        "refund_id UUID PK",
        "status TEXT NOT NULL"
      ]
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "columns": [
        "refund_id UUID PK",
        "status TEXT NOT NULL"
      ]
    }
  ],
  "edges": [
    {
      "from": "n1",
      "to": "n2",
      "label": "supplies evidence",
      "from_card": "1",
      "to_card": "N"
    },
    {
      "from": "n2",
      "to": "n3",
      "label": "supplies evidence",
      "from_card": "1",
      "to_card": "N"
    },
    {
      "from": "n3",
      "to": "n4",
      "label": "supplies evidence",
      "from_card": "1",
      "to_card": "N"
    },
    {
      "from": "n4",
      "to": "n5",
      "label": "supplies evidence",
      "from_card": "1",
      "to_card": "N"
    }
  ]
}
```

## Output

Shell: `assets/db-schema.html`. Run and checks: `style.md`.
