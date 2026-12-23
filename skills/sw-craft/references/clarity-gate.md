# Clarity gate: nothing open reaches the tasks

Tasks and implementation prompts must never carry an open question or an unsettled
conflict. A coder who meets one has to guess. This gate runs twice:

1. **Before the split is accepted** (end of Discover/Shape): every blocking question on the
   idea is answered. `record.py accept-split --idea IDEA-<slug>` refuses otherwise.
2. **Before the feature is accepted** (end of Feature, before tasks are final): every question
   on the feature is closed. Lint L-083 (open business questions) and L-014 (any
   `[NEEDS CLARIFICATION]` marker) refuse review otherwise. The accept refuses while the Open
   questions section is not `None`; lint L-018 checks it again at publish.

## Two kinds of questions

| Kind | Example | Rule |
|---|---|---|
| Blocking | Pay in the app or at the counter? Who confirms an order? | The owner must answer. No default, no guess. |
| Non-blocking | Button text, the exact reminder hour, a default page size | May be closed as a **labelled assumption** the owner accepts: "Assumed 09:00 — owner accepted, Q-012". |

A non-blocking assumption closes with who confirmed it (`_shared/references/governance.md`, Who
confirmed). A blocking question needs `human` or `both`.

## A feature passes the gate when

- **One clear purpose**: one sentence naming the actor, the situation, the result and why it
  matters. If it needs "and" to describe two results, it is two features or one too big.
- **It ships alone** once its `depends_on` features are done: it can be built, tested and shown
  with nothing else. If not, merge it with its partner or reslice.
- **Zero open questions** on it, and zero unresolved source conflicts (`divergent` rows in an
  as-is analysis have a DEC).
- **Every assumption is in sight**: a bullet under `## Check before you accept`, which the accept
  covers, a Decisions row or a Q record.
- **Every acceptance criterion is testable** and traces to a source, a Decisions row, a
  choice to check, an answered Q or a DEC.

## Conflicts

When two sources, two people, or the code and a document disagree, keep both claims in a Q
record, show both to the owner and record the choice as a DEC. Recency, seniority or
confidence alone does not settle it.

## Signs a feature is not clear yet (send it back to Discover or Shape)

- It copies a screen title ("Dashboard", "Settings page").
- Its outcome is a feature ("has filters") instead of a change for a person.
- Its criteria need numbers nobody gave.
- Two features cannot be tested without each other.
