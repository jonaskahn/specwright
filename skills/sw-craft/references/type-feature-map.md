# feature-map

## Use it for

What a release contains, by activity and by outcome.

## Use another type

The status of work → kanban. The status of an object → state.

## What the reader sees

Activities across, one coloured area per release slice, the first release on top. Each card sits
where its activity and its slice meet.

## Limits

Five activities, three slices, twelve cards. No dates and no arrows.

## Input

Declare `activities` and `slices`; each node names one of each. Cards that share a place stack up.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "feature-map",
  "title": "The first release lets a customer ask and finance answer",
  "actors": ["Shop"],
  "nodes": [
    {"id": "ask", "label": "Request a refund", "spec_ids": ["FEAT-001"], "activity": "Ask", "slice": "Ask and answer"},
    {"id": "decide", "label": "Decide a refund", "spec_ids": ["FEAT-002"], "activity": "Decide", "slice": "Ask and answer"},
    {"id": "status", "label": "See refund status", "spec_ids": ["FEAT-003"], "activity": "Follow up", "slice": "Ask and answer"},
    {"id": "part", "label": "Refund one item", "spec_ids": [], "activity": "Ask", "slice": "Less manual work"},
    {"id": "bulk", "label": "Decide several at once", "spec_ids": [], "activity": "Decide", "slice": "Less manual work"},
    {"id": "mail", "label": "Send the decision by mail", "spec_ids": [], "activity": "Follow up", "slice": "Less manual work"},
    {"id": "export", "label": "Export the month", "spec_ids": [], "activity": "Decide", "slice": "Less manual work"}
  ],
  "activities": ["Ask", "Decide", "Follow up"],
  "slices": ["Ask and answer", "Less manual work"]
}
```

## Files

Example page: `assets/feature-map.html`. Run and check it as `references/style.md` says.
