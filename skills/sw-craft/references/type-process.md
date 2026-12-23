# process

## Use it for

What each stage takes in and what it leaves behind.

## Use another type

Who does it → swimlane.

## What the reader sees

Stages in one direction, each with its input and output. One plain canvas lies underneath, or owner
areas when the nodes name two or more actors.

## Limits

Nine parts, fourteen lines, two focal parts. Past that, split where the business splits.

## Input

`input` and `output` on every node. What one stage puts out should be what the next takes in; a gap
there is a finding.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "process",
  "title": "Each step hands over one thing the next step needs",
  "actors": ["Customer", "Reviewer"],
  "nodes": [
    {"id": "n1", "label": "Take the request", "spec_ids": ["AC-001-1"], "input": "Order number", "output": "Request with date"},
    {"id": "n2", "label": "Work out the amount", "spec_ids": ["BR-001"], "input": "Request with date", "output": "Fixed amount"},
    {"id": "n3", "label": "Decide", "spec_ids": ["AC-002-1"], "input": "Fixed amount", "output": "Decision and reason"},
    {"id": "n4", "label": "Pay the money back", "spec_ids": [], "input": "Approved request", "output": "Bank reference"},
    {"id": "n5", "label": "Close the request", "spec_ids": ["AC-003-4"], "input": "Bank reference", "output": "Status Paid"}
  ],
  "edges": [
    {"from": "n1", "to": "n2", "label": "request"},
    {"from": "n2", "to": "n3", "label": "amount"},
    {"from": "n3", "to": "n4", "label": "approval"},
    {"from": "n4", "to": "n5", "label": "reference"}
  ]
}
```

## Files

Example page: `assets/process.html`. Run and check it as `references/style.md` says.
