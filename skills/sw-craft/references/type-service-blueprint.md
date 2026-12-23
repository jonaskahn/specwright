# service-blueprint

## Use it for

What the customer meets, and the work behind it that makes it happen.

## Use another type

Feelings → journey. One chain of handoffs → swimlane.

## What the reader sees

Stages across, five layers down, one colour per layer. The heavy line of visibility runs between the
counter and the back office. An empty layer says n/a.

## Limits

Nine stages. Six or more stages get narrow cells, so keep cell text to three or four words.

## Input

`cells` maps evidence, customer, frontstage, backstage and support to text. Leave a cell out only
when it does not apply; ask when it is unknown.
Shared fields, colours and checks: `references/style.md`. The example is illustrative, not policy.

```json
{
  "type": "service-blueprint",
  "title": "Three layers of work stand behind one refund button",
  "actors": ["Shop"],
  "nodes": [
    {"id": "ask", "label": "Ask", "spec_ids": ["AC-001-1"], "cells": {"evidence": "Order page", "customer": "Presses Refund", "frontstage": "Shows the amount", "backstage": "Checks the window", "support": "Order records"}},
    {"id": "wait", "label": "Wait", "spec_ids": ["AC-003-1"], "cells": {"evidence": "Status block", "customer": "Looks at the status", "frontstage": "Shows Pending approval", "backstage": "Lists open requests"}},
    {"id": "decide", "label": "Decide", "spec_ids": ["AC-002-1"], "cells": {"frontstage": "Shows the decision", "backstage": "Clerk approves or rejects", "support": "Audit log"}},
    {"id": "pay", "label": "Pay", "spec_ids": [], "cells": {"evidence": "Bank statement", "customer": "Gets the money", "backstage": "Sends the payment", "support": "Bank transfer"}},
    {"id": "close", "label": "Close", "spec_ids": ["AC-003-4"], "cells": {"evidence": "Order page", "customer": "Sees Paid", "frontstage": "Shows the date", "backstage": "Closes the request"}}
  ]
}
```

## Files

Example page: `assets/service-blueprint.html`. Run and check it as `references/style.md` says.
