# Writing for people and agents

Features, briefs, plans, tasks, cards and prompts are read by the owner, the team and coding
agents. Write so a person can review it in one pass and an agent can act on it without
guessing or spending tokens on filler. Both want the same thing: one meaning per line.

## Before you write a line

Terse lines make a sentence short. These questions decide whether it is written at all:

1. **Who acts on it, and how?** The owner accepts or refuses. The builder writes code and a
   test. A line that changes neither is left out.
2. **Where does this fact live already?** Each fact has one home; everywhere else names its ID.

   | Fact | Home |
   | --- | --- |
   | A value, limit, date rule or rounding | the business rule |
   | What a person sees in one case | the criterion |
   | A choice the agent made for the owner | `## Check before you accept` |
   | A choice the owner made | `## Decisions`, when the rule or criterion does not show it |
   | Files, signatures, extra tests | the plan |
   | How the code works today | the code; the plan points at `path:line` |

3. **Can it be seen instead of read?** Cases of one shape are one table. A path with branches
   is one picture. Neither is then told again in prose.
4. **What happens if it goes?** Delete it and read on. If the owner would decide the same and
   the builder would build the same, it stays deleted.

Length follows the size of the work. A rename is a few lines; a section that has nothing to say
is absent. Never fill a template to look complete.

## Rules
1. One fact per line. Short declarative sentences. Imperative for instructions.
2. Concrete values, not adjectives: "≤ 300 ms p95 at 50 rps", not "fast".
3. Name the actor, the input, the output. No pronouns with unclear antecedents.
4. Use IDs instead of restating: "per BR-002", not the rule text again.
5. No hedges: drop each Hedge word (Word lists below).
6. No filler: drop each Filler phrase (Word lists below).
7. Unknowns are explicit, one marker per artifact: a feature or rule card
   `[NEEDS CLARIFICATION: Q-NNN]` (lint L-014 counts it); an idea brief
   `Unknown — open question`; a plan, task or prompt `UNKNOWN`. Never "TBD".
8. Lists over paragraphs when items are parallel. Tables for decision logic.
9. Keep required template sections (a feature: Goal, Acceptance criteria). Drop an optional one that would only say None.
10. Do not repeat across sections or files (Before you write a line). A pointer that says only
    "as worded in AC-001-3" is a repeat too: delete the row. Lint warns (L-088, L-089, L-090).
11. Shorten by cutting words, never conditions. Keep every not, never, no, only, except,
    unit and limit; a dropped negation costs more than every word saved.
12. Payload is copied, not retyped: IDs, hashes, commands, paths, field names, numbers and
    quoted source text stay exactly as the script or source gave them.

## Terse lines

Every word in a spec file is read by an agent, often many times, and paid for each time. Write
the shortest line that keeps its full meaning.

Where: `audience.md`, Spec wording. Briefs, Purpose cards, questions and anything put to the
owner keep whole sentences in both audiences.

- Lead with the point: the outcome first, then the condition, then the reason.
- Short words: "add", not "implement support for". Known acronyms are fine (API, DB, UI);
  made-up short forms are not (cfg, impl, svc).
- Drop a, an and the when the line still reads in one pass. A fragment is fine.
- One idea per sentence, at most 20 words. Active voice. One term per thing across the file.
- No arrows or symbols in place of words. Two exceptions: ` · ` separates list items on one
  line; `->` only inside a code signature (`request(order) -> RefundRequest`).
- List IDs in full: `AC-001-1, AC-001-2`, never a range.
- When short and clear pull apart, clear wins: write the full sentence.

Before: "In order to make sure the refund window is right, the system should probably count the
days using the time zone of the shop and not the one of the server."
After (task `Do:`, a choice the AC leaves open): "Count days in the shop's time zone."

## Word lists

The one home of these lists: `style_check.py` reads them from here. A Vague word needs a
number or a rule (a BR or NFR ID) on its line; a digit inside another ID (AC-001-2) is no number.

- Hedge: should probably, probably, might, maybe, hopefully, ideally, as needed, if possible,
  as appropriate, appropriate, user-friendly, etc., and so on, various, some, somehow, tbd,
  to be decided
- Filler: in order to, it is important to note, it should be noted, basically, please note,
  please, simply, just, really, actually, obviously, of course
- Vague: fast, slow, large, small, many, few, soon, recent, secure, scalable, robust, simple,
  easy, intuitive, flexible, reasonable, normal, standard, optimal, efficient, quickly

## Check
`_shared/scripts/finish.py` runs `style_check.py` on the station's artifacts and reports each
hedge, filler phrase or unquantified word as a warning with file:line. Fix the line; do not
weaken the word list to hide a hit.

## Example
Before: "The system should ideally respond quickly and show an appropriate error if something
goes wrong with the payment."
After:
- Then the confirmation shows within 2 s (NFR-PERF-001).
- Then a declined card shows "Payment declined" and keeps the cart (AC-004-3).
