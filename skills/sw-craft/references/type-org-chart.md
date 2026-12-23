# org-chart

## Use it for

Who answers to whom, and what each one owns.

## Use another type

How work moves → swimlane.

## What the reader sees

The top role stands alone, each line below it has its own coloured area, and the role text stands
under the name.

## Limits

Nine parts, fourteen lines, two focal parts. Past that, split where the business splits.

## Input

`role` on every node, edges from the lead to the report. Use roles, not private names, in a public
spec. A line shows reporting, never approval.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "org-chart",
  "title": "Refund questions end with the head of finance",
  "actors": ["Customer", "Reviewer"],
  "nodes": [
    {"id": "n1", "label": "Head of shop", "spec_ids": [], "role": "Owns the product"},
    {"id": "n2", "label": "Head of finance", "spec_ids": ["AC-002-1"], "role": "Owns refund policy"},
    {"id": "n3", "label": "Head of support", "spec_ids": [], "role": "Owns customer contact"},
    {"id": "n4", "label": "Refund clerks", "spec_ids": [], "role": "Decide requests"},
    {"id": "n5", "label": "Payment clerk", "spec_ids": [], "role": "Sends the money"},
    {"id": "n6", "label": "Support agents", "spec_ids": [], "role": "Answer customers"}
  ],
  "edges": [
    {"from": "n1", "to": "n2", "label": "leads"},
    {"from": "n1", "to": "n3", "label": "leads"},
    {"from": "n2", "to": "n4", "label": "leads"},
    {"from": "n2", "to": "n5", "label": "leads"},
    {"from": "n3", "to": "n6", "label": "leads"}
  ]
}
```

## Files

Example page: `assets/org-chart.html`. Run and check it as `references/style.md` says.
