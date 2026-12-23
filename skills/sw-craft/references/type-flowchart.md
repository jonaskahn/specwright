# flowchart

## Use it for

Rules that send two cases down two paths.

## Use another type

The status of one object → state. Who does the work → swimlane.

## What the reader sees

Pills start and end, hexagons ask, boxes act, a dot joins paths. The main path runs one way without
turning back. A refusal that ends the case stands in its own lane at the side, on the same line as
the question that refuses it. When nodes name two or more actors, their areas form the ground.

## Limits

Nine nodes, three ways out of one question. A fourth way means the question hides a second one.

## Input

Node `kind` is start, end, step, decision or merge. Every way out of a decision carries its
condition. Name the refusals ("Refused: too late") or set `refused: true`.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "flowchart",
  "title": "A refund can be asked for up to day 14, if no earlier request blocks it",
  "actors": ["Customer", "Shop", "Finance"],
  "nodes": [
    {"id": "ask", "label": "Ask on the order page", "spec_ids": ["AC-001-4"], "kind": "start", "actor": "Customer"},
    {"id": "earlier", "label": "Earlier request?", "spec_ids": ["BR-002"], "kind": "decision", "actor": "Shop"},
    {"id": "day", "label": "Day since delivery?", "spec_ids": ["BR-001"], "kind": "decision", "actor": "Shop"},
    {"id": "full", "label": "100% waits for approval", "spec_ids": ["AC-001-1"], "kind": "end", "actor": "Finance"},
    {"id": "half", "label": "50% waits for approval", "spec_ids": ["AC-001-2"], "kind": "end", "actor": "Finance"},
    {"id": "open", "label": "Refused: one is open", "spec_ids": ["AC-001-6"], "kind": "end", "actor": "Shop"},
    {"id": "late", "label": "Refused: too late", "spec_ids": ["AC-001-3"], "kind": "end", "actor": "Shop"}
  ],
  "edges": [
    {"from": "ask", "to": "earlier", "label": "order"},
    {"from": "earlier", "to": "day", "label": "none, or one rejected"},
    {"from": "earlier", "to": "open", "label": "open, approved, or two rejected"},
    {"from": "day", "to": "full", "label": "day 0 to 7"},
    {"from": "day", "to": "half", "label": "day 8 to 14"},
    {"from": "day", "to": "late", "label": "day 15 or later"}
  ]
}
```

## Files

Example page: `assets/flowchart.html`. Run and check it as `references/style.md` says.
