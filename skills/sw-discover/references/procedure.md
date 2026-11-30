# sw-discover — procedure

Load this file when a step in SKILL.md is unclear, a script exits with an error, or the case is
an edge case named below. Kernel rules (`_shared/references/kernel.md`) are not repeated here.

## Scripts

| Command | Exit | Meaning |
| --- | --- | --- |
| `scripts/discover.py check IDEA-<slug>` | 0 / 1 / 2 | ok, errors to fix, usage or file error. JSON lists `errors`, `discuss`, `agreement`, `confirmed_by`. |
| `scripts/discover.py show IDEA-<slug>` | 0 / 2 | prints the whole brief and its hash |
| `scripts/discover.py agree IDEA-<slug> --hash <h> --by human\|agent\|both` | 0 / 1 | records the agreement; refuses a failing card or a changed brief |
| `_shared/scripts/record.py q new ... --affects IDEA-<slug>` | 0 / 2 | saves a question on the idea under discussion (no brief needed yet) |
| `_shared/scripts/record.py q answer Q-NNN ...` | 0 / 2 | refuses vague answers ("not sure", "TBD", "later") |

## What `check` holds

Errors (the split cannot be accepted):

- the Purpose card's first sentence is missing, a placeholder or Unknown;
- Direction or Appetite is missing or Unknown;
- Value is missing, Unknown or vague (at every depth: ask the user);
- any other section still says Unknown or holds a template placeholder;
- any question on the idea is unanswered (open, proposed or assumed);
- the idea has mockups and a screen has no `→ pain → slice` or `not needed — reason` line.

`discuss` points (talk them through, they do not block): any line in the Purpose card, Success
or Riskiest assumptions marked `analyst-recommended`.

## Question states

A new question starts `proposed` (asked, not yet confirmed as relevant). `proposed` and `open`
both count as open for every gate. An answered question writes its DEC; do not add a
second one.

## "Not sure" answers

"Not sure" is not an answer. When the owner takes your recommendation, record it as
`analyst-recommended, accepted by the owner` and list it under Riskiest assumptions with how it
will be checked. A success threshold or a money question the owner cannot answer stays an open question; the
brief is not written until it is answered.

## The agreement

The owner agrees to the whole brief, so `show` prints all of it. The agreement is bound to the
brief's body hash (front matter excluded): any later edit makes it `stale`, and `record.py
accept-split --idea` refuses until the owner agrees again. `--by` records who confirmed:
`human` (the person said yes), `agent` (you decided alone, for example unattended or because
the person told you to decide), `both` (you checked it and the person said yes).

## Synthesis mode

When the user pasted a lot, play it back in the chat at once, separating facts (with source),
proposals (someone's solution) and unknowns, then ask only about conflicts, gaps that block a
decision, and the riskiest assumption.

## Gotchas

- A screen is not a problem; naming an API is not an outcome.
- A tool the user already runs belongs in Today or Constraints; it is not leakage.
- `None — reason` is fine where the user confirmed there is nothing.
