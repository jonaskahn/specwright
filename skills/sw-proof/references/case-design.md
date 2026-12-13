# Case design

A manual test case is what one tester does by hand to see one thing hold. The feature is the test
basis: everything in a case comes from it, with its own values. Nothing is invented; what the
feature leaves open is reported, not guessed.

## From the feature to cases

| The feature holds | Write | Type |
| --- | --- | --- |
| An acceptance criterion (Given/When/Then) | one case per criterion, Given as preconditions, When as steps, Then as the expected result, the criterion's own values | `positive` (or `negative` when the Then is a refusal) |
| A business rule with numbers (days, amounts, limits) | **boundary values**: each edge and just past it (days 0-7 / 8-14 / 15+ → 7, 8, 14, 15), one value inside each range | `boundary` |
| A rule that joins conditions (A and B, A or not C) | **decision table**: one case per combination that changes the outcome; merge those that do not | `positive` / `negative` |
| A state diagram or a status field | **state transition**: each allowed move once, each refused move once | `state` |
| Edge cases and error behaviour | one case per line, ending on the message or the state the feature names | `negative` |
| UI/UX states (empty, loading, error, default) | one case per state, what the screen shows | `ui` |
| An NFR a person can judge (wording, accessibility, a visible limit) | one case | `nfr` |
| An NFR that needs a tool (load, response time, uptime) | no case: list it in `not_covered` with the reason | — |
| Out of scope | no case, on purpose | — |

Priority: `high` for a criterion's main path and anything about money, data loss, security or
the law; `medium` for boundaries and errors; `low` for UI states and wording.

## Wording

- **Title:** a name, not a sentence, under 80 characters: verb + what + condition.
  `Refuse a refund request on day 15`, not `Verify that refunds work correctly.`
- **Preconditions:** the state before step 1, with values: `Order ORD-1002 was delivered 15
  days ago`. Setup steps that the tester performs go in steps, not here.
- **Steps:** one action each, imperative, under 160 characters: `Open order ORD-1002`,
  `Choose Request refund`. No `then`, no `;`: split instead.
- **Test data:** the exact input of that step: `ORD-1002`, `1,200,000 VND`, `day 15`.
- **Expected result:** what the tester sees, with the feature's values and words:
  `The message "The 14-day refund window for this order has ended." is shown`. Never
  `works`, `correctly`, `as expected`, `successfully`, `properly`, `etc.` (the check refuses them).
  Every case's last step has one; a middle step has one only when there is something to see.
- **Postconditions:** what must be true afterwards, when it matters: `No refund request is
  stored`.
- **Traces:** the criterion and rule IDs the case proves: `AC-004-2`, `BR-001`.

## The file

`work/<group>/FEAT-NNN/tests/FEAT-NNN.proof.json`:

```json
{
  "feature": "FEAT-004",
  "scope": "REF",
  "feature_hash": "set by proof.py stamp",
  "cases": [
    {
      "id": "TC-004-01",
      "title": "Accept a refund request on day 5",
      "traces": ["AC-004-1"],
      "priority": "high",
      "type": "positive",
      "preconditions": ["Order ORD-1001 for 1,200,000 VND was delivered 5 days ago"],
      "steps": [
        {"action": "Open order ORD-1001", "data": "ORD-1001", "expected": ""},
        {"action": "Choose Request refund and submit", "data": "", "expected": "A request for 1,200,000 VND shows with status \"Pending approval\""}
      ],
      "postconditions": ["The request is stored once"]
    }
  ],
  "not_covered": [{"ref": "NFR-REF-001", "reason": "p95 under load needs a load tool, not a tester"}]
}
```

IDs: `TC-<feature number>-<two digits>`, in the order a tester would run them; a case that
stays keeps its ID when the feature changes. `proof.py check` refuses an uncovered criterion, a
rule with numbers but no boundary case, an NFR neither covered nor set aside, vague expected
results, long titles and steps that hold two actions.
