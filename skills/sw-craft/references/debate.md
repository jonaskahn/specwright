# Independent review (debate)

Goal: the owner finalizes with understanding, after the draft survived people who did not
write it. Reviewers find problems; the author defends or fixes; disputes reach the owner.

## Independence
- Best: one subagent per reviewer (Claude Code Task/agents, or any host that starts a fresh context),
  each given only `review/FEAT-NNN.brief.md`. Record `independence: subagent`.
- No subagents (chat): run each role as its own pass, re-reading only the brief's files and
  ignoring your authoring reasoning. Record `independence: same-session`; the pack shows it.

## Roles
Two roles review every feature:

| Role | Asks |
| --- | --- |
| builder | Where would I have to guess to build it (data, states, errors, limits, existing code)? |
| tester | Can I write one pass and one fail test per AC from the text alone? |

## Lenses: reviewers picked for this feature
A lens is one more reviewer with a viewpoint this feature needs. Lenses come from what the
idea and the feature are about. No kind of project has a fixed list: a hobby tool that stores
passwords gets `security`; a billing product's "rename a label" feature gets none.

1. Read the idea and the feature. Pick the lenses this feature needs. No trigger list decides.
2. `scripts/debate.py lenses --feat FEAT-NNN` is a hint only. It prints up to three lenses the
   words suggest, each with its lines. Drop one that does not matter here. Add one the words
   missed: `critic` for a feature built from mixed or thin sources, text in another language,
   or `domain:<field>` (`domain:clinical`, `domain:logistics`). At most three.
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

No need means no lens: the two roles are the review.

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

## Round
One round, in this order:
1. Reviewers raise findings.
2. The author answers each one. Fixes edit the draft.
3. Run `debate.py seal`.

No second reviewer pass. Every rebutted major or blocker goes to the owner in the pack. Run a
second pass only when the owner asks; reviewers then mark each rebuttal `withdrawn` or keep it.

## Finalizable
`debate.py check` passes when every row is valid, accepted fixes are sealed to the current hash,
the draft did not change after review, and no blocker is open. Held majors and open items do
not fail the check: the owner sees them and decides. The questions of open items still close
before accept.
