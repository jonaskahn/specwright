# line

## Best for

Ordered values, ranks or distributions.

## Not this type

Use scatter for independent x/y observations.

## Layout and meaning

Categories retain source order. Variants distinguish lines, endpoints, distributions, centered composition and ranks.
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
  "type": "line",
  "title": "Refund example \u00b7 line",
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
      "values": [
        2,
        4,
        3,
        6
      ]
    },
    {
      "id": "n2",
      "label": "Policy",
      "spec_ids": [],
      "values": [
        3,
        5,
        4,
        7
      ]
    },
    {
      "id": "n3",
      "label": "Decision",
      "spec_ids": [],
      "values": [
        4,
        6,
        5,
        8
      ]
    },
    {
      "id": "n4",
      "label": "Settlement",
      "spec_ids": [],
      "values": [
        5,
        7,
        6,
        9
      ]
    },
    {
      "id": "n5",
      "label": "Notice",
      "spec_ids": [],
      "values": [
        6,
        8,
        7,
        10
      ]
    }
  ],
  "edges": [],
  "unit": "Illustrative cases",
  "categories": [
    "Intake",
    "Review",
    "Decision",
    "Handoff"
  ]
}
```

## Output

Shell: `assets/line.html`. Run and checks: `style.md`.

## Anti-patterns

Variants: line, slopegraph (exactly two categories), ridgeline (per-series distribution baselines), streamgraph (centered stacked amounts), bump (ranks). Values share units; zero values are not missing data.
