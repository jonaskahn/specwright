# uml-class

## Best for

Attributes, operations and typed relationships.

## Not this type

Use ER for conceptual multiplicity only.

## Layout and meaning

Class compartments separate attributes from operations; end markers show the relation kind and each connector names it.
Meaning comes from labels, shape, relationships and source IDs, not decoration.
Compare the complete source values below the figure before hand-off.

## Complexity budget

At most 7 items, fourteen connections where applicable, two focal source-linked cards.
Split by business boundary rather than shrink labels. The paragraph gate still
refuses fewer than five items and one actor; never invent an actor to bypass it.

## JSON additions

The common contract in references/style.md applies. This complete illustrative
input shows every required field. Source order is retained unless a calendar or
parent relation determines position. Omitted observations must be resolved, not
silently replaced with policy. Unknown fields are rejected.

```json
{
  "type": "uml-class",
  "title": "Refund example \u00b7 uml-class",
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
      "attributes": [
        "+ refundId: Identifier"
      ],
      "operations": [
        "+ inspect(): Decision"
      ]
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "attributes": [
        "+ refundId: Identifier"
      ],
      "operations": [
        "+ inspect(): Decision"
      ]
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "attributes": [
        "+ refundId: Identifier"
      ],
      "operations": [
        "+ inspect(): Decision"
      ]
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "attributes": [
        "+ refundId: Identifier"
      ],
      "operations": [
        "+ inspect(): Decision"
      ]
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "attributes": [
        "+ refundId: Identifier"
      ],
      "operations": [
        "+ inspect(): Decision"
      ]
    }
  ],
  "edges": [
    {
      "from": "n1",
      "to": "n2",
      "label": "supplies evidence",
      "kind": "association"
    },
    {
      "from": "n2",
      "to": "n3",
      "label": "supplies evidence",
      "kind": "association"
    },
    {
      "from": "n3",
      "to": "n4",
      "label": "supplies evidence",
      "kind": "association"
    },
    {
      "from": "n4",
      "to": "n5",
      "label": "supplies evidence",
      "kind": "association"
    }
  ]
}
```

## Output

Shell: `assets/uml-class.html`. Run and checks: `style.md`.
