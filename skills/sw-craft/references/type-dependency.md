# dependency

## Best for

Fan-in, shared dependencies and cycles.

## Not this type

Use tree for single-parent decomposition.

## Layout and meaning

Directed connections retain shared dependencies and cycles; a dashed return closes a cycle and each card shows its fan-in.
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
  "type": "dependency",
  "title": "Refund example \u00b7 dependency",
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
      "version": "Baseline"
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "version": "Baseline"
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "version": "Baseline"
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "version": "Baseline"
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "version": "Baseline"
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

Shell: `assets/dependency.html`. Run and checks: `style.md`.
