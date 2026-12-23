# sequence

## Use it for

Who tells whom what, in time order.

## Use another type

Responsibility → swimlane. States → state.

## What the reader sees

One coloured column per participant, time runs down. A full line asks, a dashed line answers, an
open arrowhead does not wait. The bar shows who is at work.

## Limits

Nine participants, eighteen messages, two frames.

## Input

Nodes are the participants. Edge `kind` is call, return or async. `frames` take `kind` (alt, opt,
loop), `label`, and `start` and `end` as message numbers counted from 0. Frames never overlap: draw
nested cases apart.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "sequence",
  "title": "The amount is checked and stored in one step, so two clicks make one request",
  "actors": ["Refund service"],
  "nodes": [
    {"id": "customer", "label": "Customer", "spec_ids": []},
    {"id": "page", "label": "Order page", "spec_ids": ["FEAT-001"]},
    {"id": "rules", "label": "Refund rules", "spec_ids": ["BR-001"]},
    {"id": "orders", "label": "Orders database", "spec_ids": []},
    {"id": "mail", "label": "Mail partner", "spec_ids": []}
  ],
  "edges": [
    {"from": "customer", "to": "page", "label": "asks for a refund", "kind": "call"},
    {"from": "page", "to": "rules", "label": "request(order, now)", "kind": "call"},
    {"from": "rules", "to": "rules", "label": "works out the day", "kind": "call"},
    {"from": "rules", "to": "orders", "label": "checks, then saves", "kind": "call"},
    {"from": "orders", "to": "rules", "label": "one row, 600,000 VND", "kind": "return"},
    {"from": "rules", "to": "page", "label": "Pending approval", "kind": "return"},
    {"from": "page", "to": "customer", "label": "request sent", "kind": "return"},
    {"from": "page", "to": "mail", "label": "confirmation", "kind": "async"}
  ],
  "frames": [{"kind": "opt", "label": "no open request", "start": 3, "end": 4}]
}
```

## Files

Example page: `assets/sequence.html`. Run and check it as `references/style.md` says.
