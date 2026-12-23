# er

## Use it for

The things a feature remembers, and how many of one belong to another.

## Use another type

Column types and indexes belong to the technical design, not to this picture. States → state.

## What the reader sees

One table per thing, its fields listed, key and reference marked at the right. The line ends show
one, none or many.

## Limits

Nine things with four fields each. Split around the thing the rest belongs to.

## Input

`fields` are names, with PK or FK in front where it applies. Each edge needs `from_card` and
`to_card`: 1, N, 0..1 or 1..*. Never guess storage details.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "er",
  "title": "An order can hold two refund requests, but only one of them open",
  "actors": ["Refund service"],
  "nodes": [
    {"id": "customer", "label": "Customer", "spec_ids": [], "fields": ["PK id", "name", "email"]},
    {"id": "order", "label": "Order", "spec_ids": ["BR-001"], "fields": ["PK id", "FK customer_id", "paid_total", "delivered_on"]},
    {"id": "request", "label": "Refund request", "spec_ids": ["BR-002"], "fields": ["PK id", "FK order_id", "amount", "status"]},
    {"id": "decision", "label": "Decision", "spec_ids": ["AC-002-1"], "fields": ["PK id", "FK request_id", "reason", "decided_by"]},
    {"id": "payment", "label": "Payment", "spec_ids": [], "fields": ["PK id", "FK request_id", "paid_on"]}
  ],
  "edges": [
    {"from": "customer", "to": "order", "label": "places", "from_card": "1", "to_card": "N"},
    {"from": "order", "to": "request", "label": "is refunded by", "from_card": "1", "to_card": "N"},
    {"from": "request", "to": "decision", "label": "is decided by", "from_card": "1", "to_card": "0..1"},
    {"from": "request", "to": "payment", "label": "is paid by", "from_card": "1", "to_card": "0..1"}
  ]
}
```

## Files

Example page: `assets/er.html`. Run and check it as `references/style.md` says.
