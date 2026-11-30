# Independent review (debate)

Goal: the owner finalizes with understanding, after the draft survived people who did not
write it. Reviewers find problems; the author defends or fixes; disputes reach the owner.

## Independence
- Best: four subagents (Claude Code Task/agents, or any host that starts a fresh context),
  each given only `review/FEAT-NNN.brief.md`. Record `independence: subagent`.
- No subagents (chat): run each role as its own pass, re-reading only the brief's files and
  ignoring your authoring reasoning. Record `independence: same-session`; the pack shows it.

## Roles
| Role | Asks |
| --- | --- |
| user | Does it remove the pain in the Purpose card? What would the person still complain about? What does it add that nobody needed? |
| critic | Is anything ambiguous, contradictory, unsupported by sources, or out of scope? |
| builder | Where would I have to guess to build it (data, states, errors, limits, existing code)? |
| tester | Can I write one pass and one fail test per AC from the text alone? |

For a change or fix, all roles also read the target story and the analysis: regression
guards, delta correctness, migration of existing data.

## Severity
blocker: build or test would go wrong or stall · major: likely rework or a wrong edge case ·
minor: clarity only. At most 8 findings per role, most severe first, each with evidence.

## Author responses
| Response | Resolution must hold |
| --- | --- |
| accepted | the fix made in the draft (one line) |
| rebutted | evidence: an ID (AC, BR, BO, NFR, Q, DEC, IDEA), a SRC or CODE cite, a line number (L42), or a quoted line of at least three words |
| open | Q-NNN (saved with record.py) or `owner` |

## Rounds
1. Reviewers raise findings. 2. Author answers; fixes edit the draft. 3. Reviewers mark each
rebuttal `holds` or `withdrawn` in the Verdict column; nothing else changes. Round 2 is
required whenever a blocker or major finding was rebutted: `debate.py check` refuses until each
has a Verdict. A minor rebuttal needs none. Then `debate.py seal`.
Two rounds at most; anything still held or open goes to the owner in the pack.

## Finalizable
`debate.py check` passes when every row is valid, accepted fixes are sealed to the current hash,
the draft did not change after review, and no blocker is open. Held majors do not block the
debate check: the owner sees them and decides. An `open` finding's question must still be
answered before the accept (`review.py accept` refuses while it is unanswered).
