# Writing for people and agents

Features, briefs, plans, tasks, cards and prompts are read by the owner, the team and coding
agents. Write so a person can review it in one pass and an agent can act on it without
guessing or spending tokens on filler. Both want the same thing: one meaning per line.

## Rules
1. One fact per line. Short declarative sentences. Imperative for instructions.
2. Concrete values, not adjectives: "≤ 300 ms p95 at 50 rps", not "fast".
3. Name the actor, the input, the output. No pronouns with unclear antecedents.
4. Use IDs instead of restating: "per BR-002", not the rule text again.
5. No hedges: drop "should probably", "might", "ideally", "as needed", "if possible",
   "appropriate", "user-friendly", "etc.", "and so on", "various", "some".
6. No filler: drop "In order to", "It is important to note", "Basically", "Please", "really",
   "actually".
7. Unknowns are explicit: `UNKNOWN` or a Q-NNN link. Never a vague placeholder or "TBD".
8. Lists over paragraphs when items are parallel. Tables for decision logic.
9. Keep required template sections (a feature: Goal, Acceptance criteria). Drop an optional one that would only say None.
10. Do not repeat across sections. The card summarises; the feature holds the contract once.
11. Shorten by cutting words, never conditions. Keep every not, never, no, only, except,
    unit and limit; a dropped negation costs more than every word saved.
12. Payload is copied, not retyped: IDs, hashes, commands, paths, field names, numbers and
    quoted source text stay exactly as the script or source gave them.

## Words that need a number or a rule
fast, slow, large, small, many, few, soon, recent, secure, scalable, robust, simple, easy,
intuitive, flexible, reasonable, normal, standard, optimal, efficient.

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
