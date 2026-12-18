# Independent review (debate)

Goal: the owner finalizes with understanding, after the draft survived people who did not
write it. Reviewers find problems; the author defends or fixes; disputes reach the owner.

## Independence
- Best: one subagent per reviewer (Claude Code Task/agents, or any host that starts a fresh
  context), each given only `review/FEAT-NNN.brief.md`. Record `independence: subagent`.
- No subagents (chat): run each role as its own pass, re-reading only the brief's files and
  ignoring your authoring reasoning. Record `independence: same-session`; the pack shows it.

## Roles
No feature skips review. One `critic` reviews every feature (sign-off optional, at any
depth). Under `signoff: required` two roles review it instead: builder and tester.
`review.py accept` waits for the review either way. `debate.py brief` and `start` read the
governance and write the right roles.

| Role | When | Asks |
| --- | --- | --- |
| critic | sign-off optional | Is anything ambiguous, contradictory, unsupported by sources, or out of scope? |
| builder | sign-off required | Where would I have to guess to build it (data, states, errors, limits, existing code)? |
| tester | sign-off required | Can I write one pass and one fail test per AC from the text alone? |

Only a recorded owner reason skips it: `review.py accept ... --skip-debate "<reason>"`.

## Lenses: reviewers picked for this feature
A lens is one more reviewer with a viewpoint this feature needs. Lenses come from what the
idea and the feature are about. No kind of project has a fixed list: a hobby tool that stores
passwords gets `security`; a billing product's "rename a label" feature gets none.

1. Read the idea and the feature. Most features need no lens: add one only for a real risk
   the core review would miss (money, personal data, security). No trigger list decides.
2. `scripts/debate.py lenses --feat FEAT-NNN` is a hint only. It prints up to three lenses the
   words suggest, each with its lines. Drop one that does not matter here. Add one the words
   missed: `critic` for a feature built from mixed or thin sources, text in another language,
   or `domain:<field>` (`domain:clinical`, `domain:logistics`). At most three; the script
   refuses a fourth.
   Say each choice and its reason in one line; the owner may change it.
3. `scripts/debate.py brief --feat FEAT-NNN --lens <name> ...` and `start` with the same
   `--lens` flags. Each lens is one more independent reviewer, briefed like the roles.
   Findings carry the lens name in the Role column.

| Lens | Asks |
| --- | --- |
| critic | Is anything ambiguous, contradictory, unsupported by sources, or out of scope? |
| security | Who may do each action, and what stops everyone else? |
| privacy | What personal data, seen by whom, kept how long, removed how? |
| money | Is every amount, rounding, tax and limit right, and never applied twice? |
| compliance | Which rule or contract applies, and where is the proof kept? |
| data | What happens to existing records, duplicates and a half-finished run? |
| experience | What does a first-time user see at each step, and how do they recover? |
| operations | How is it turned on, watched, rolled back and repaired? |
| performance | Is every speed or size claim measurable, with a load and a method? |
| integration | What is sent and received, and what if the other side is slow or down? |
| `domain:<field>` | Does the feature match how that field really works? |

No need means no lens: the roles are the review.

## Personas: the people who will use it
A persona is one more reviewer who reads the feature as a real person from the agreed idea
brief. Write it `persona:<role>`, for example `persona:ward-nurse`.

- Personas come only from the People section of the idea brief the owner agreed. `debate.py
  lenses` lists them under `personas`. A name the brief does not hold is refused, and so is
  any persona while the brief is not agreed (or changed after the agreement).
- At most two. They do not count against the three lenses. Pick the people who use the
  feature most, or whose day it changes most.
- The persona reads every acceptance criterion in their real use: the device in hand, the
  place, how often they do it, and what they do today instead. They list where they would get
  stuck, be confused or be blocked.
- Findings carry `persona:<role>` in the Role column.

A finding that needs a technical decision rather than a feature edit (a cache, a timeout, a
migration path, a load the design cannot carry) is not fixed in the feature: raise it as a
concern (`record.py concern new --raised-by review`, `_shared/references/concern.md`).

For a nested CR, all roles also read the feature and any as-is analysis: regression
guards, delta correctness, migration of existing data.

## Severity
blocker: build or test would go wrong or stall · major: likely rework or a wrong edge case ·
minor: clarity only. At most 8 findings per role, most severe first, each with evidence.

## Author responses
| Response | Resolution must hold |
| --- | --- |
| accepted | the fix made in the draft (one line) |
| rebutted | evidence: AC/BR/NFR ID, SRC or CODE cite, or quoted line |
| open | Q-NNN (saved with record.py) or `owner` |

## Reply: one answer to a rebutted blocker
Review is a findings table, not a long argument. Debate happens only where it matters: when
the author rebuts a blocker, the reviewer who raised it answers once in Reply. A rebutted
major or minor closes on the author's evidence; the pack still lists it.

| Reply | Means |
| --- | --- |
| `withdrawn` | the rebuttal convinced the reviewer; the finding closes |
| `holds` + evidence | the reviewer keeps it, with an AC/BR/NFR ID, SRC or CODE cite, or quoted line |

Majors, minors, accepted and open rows get no reply. `debate.py rebuttals` lists the rebuttals still
waiting; give each one back to the same reviewer with the author's Resolution.

## Round
One round, in this order:
1. Reviewers raise findings.
2. The author answers each one. Fixes edit the draft.
3. The reviewer replies once to each rebutted blocker.
4. Run `debate.py seal`.

No second round. Every finding that holds goes to the owner: the pack shows the reviewer's
side and the author's side, and the owner decides. Run another round only when the owner asks.

A record started before the Reply column keeps the old rule: no replies, and every rebutted
blocker goes to the owner.

## Finalizable
`debate.py check` passes when every row is valid, every rebutted blocker has its reply, accepted fixes are sealed to the current hash, the draft did not change after review,
no blocker is open, and the lenses and personas are within their caps. Findings that hold and
open items do not fail the check: the owner sees them and decides. Questions of open items
still close before accept.
