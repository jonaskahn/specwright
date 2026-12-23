# journey

## Use it for

One person going through stages, with what they touch and how it feels.

## Use another type

No evidence for the feelings → flowchart. Work behind the counter → service-blueprint.

## What the reader sees

One column per stage, coloured by who owns the stage, with the feeling curve below. A mark and its
height show high, neutral or low; there is no score.

## Limits

Six stages, two pain marks, and pain only on a low stage.

## Input

Each node needs `feeling`, `touchpoint` and `owner`; `pain: true` is optional. `actors` holds
exactly one persona. The Mermaid copy needs numbers, the picture does not show them.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "journey",
  "title": "The wait for a decision is where customers lose trust",
  "actors": ["Customer"],
  "nodes": [
    {"id": "find", "label": "Find the refund offer", "spec_ids": ["AC-001-4"], "feeling": "neutral", "touchpoint": "Order page", "owner": "Shop", "pain": false},
    {"id": "ask", "label": "Ask for the refund", "spec_ids": ["AC-001-1"], "feeling": "high", "touchpoint": "Order page", "owner": "Shop", "pain": false},
    {"id": "wait", "label": "Wait for a decision", "spec_ids": ["AC-002-1"], "feeling": "low", "touchpoint": "No message", "owner": "Finance", "pain": true},
    {"id": "read", "label": "Read the decision", "spec_ids": ["AC-003-1"], "feeling": "neutral", "touchpoint": "Order page", "owner": "Shop", "pain": false},
    {"id": "money", "label": "Get the money", "spec_ids": [], "feeling": "high", "touchpoint": "Bank statement", "owner": "Bank", "pain": false}
  ]
}
```

## Files

Example page: `assets/journey.html`. Run and check it as `references/style.md` says.
