# dp-security-matrix

## Best for

Role-to-resource permission decisions.

## Not this type

Use heatmap for measured intensity.

## Layout and meaning

Permission cells show ALLOW, DENY or UNKNOWN as text and symbols; unknown is never silently denied.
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
  "type": "dp-security-matrix",
  "title": "Refund example \u00b7 dp-security-matrix",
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
      "permissions": [
        "allow",
        "deny",
        "unknown"
      ]
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "permissions": [
        "allow",
        "deny",
        "unknown"
      ]
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "permissions": [
        "allow",
        "deny",
        "unknown"
      ]
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "permissions": [
        "allow",
        "deny",
        "unknown"
      ]
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "permissions": [
        "allow",
        "deny",
        "unknown"
      ]
    }
  ],
  "edges": [],
  "columns": [
    "Policy",
    "Draft",
    "Evidence"
  ]
}
```

## Output

Shell: `assets/dp-security-matrix.html`. Run and checks: `style.md`.
