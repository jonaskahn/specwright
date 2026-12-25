# sw-craft procedure — Discover and Shape

Load only when a SKILL.md step is unclear or a script errors. Kernel rules are not repeated.

## Discover

1. Resolve scope before writing: explicit argument, qualified ID, project path, flat
   manifest, then ask. Never guess a write scope.
2. Read everything the user gave (message, files, mockups) and existing Q/DEC records.
3. The brief file must exist before a question about the idea: `record.py q new --affects
   IDEA-<slug>` refuses until `analysis/ideas/IDEA-<slug>.md` does (SKILL.md step 3).
4. A question that stays open or waits for someone not here becomes a Q record, blocking by
   default, `--non-blocking` for a detail, with its options (`--option`) and the recommended
   one (`--default <letter> --default-why "…"`); its answer goes in with `record.py q answer`,
   which already writes the DEC, so never add a second one. A new question starts `proposed`
   (asked, not yet confirmed as relevant); every gate counts `proposed` and `open` as open.
   Record a taken recommendation as `analyst-recommended, accepted by the owner`.
   How to run the talk (mockups, directions, push-back, "not sure" answers, sources as
   material) is in `references/discover.md`.
5. Fill the Mockup map: one line per screen that bears on a ranked pain, and one grouped
   "not needed — reason" line for the rest. Run `scripts/discover.py check IDEA-<slug>`: fix
   every error with the owner; talk through every `discuss` point. Each is your
   recommendation, not the owner's answer: handle it as discover.md "When the owner keeps
   saying 'not sure'" says before you ask. Show the whole brief with its hash, led by the
   Purpose card and the `discuss` points. The owner agrees to all of it except the slices.
   A later brief edit makes the agreement stale; show and agree again (who may confirm:
   `_shared/references/governance.md`, Who confirmed).
6. Value (how it makes or saves money): at `depth: full` it is a blocking question and
   `discover.py check` fails without it. At `depth: light` it may stay Unknown, said openly.
   Discover ends when the purpose is agreed and no blocking question on the idea is open.

## Shape

Steps are in SKILL.md (step 4). What it leaves out:

1. Name the business objective the features serve when the evidence names one (`--bo BO-001`).
   Otherwise leave `bo:` empty; this is not a blocking question.
2. Optional advisory: `scripts/leakage.py <brief>` flags technology words in Problem and
   Purpose card. Reword what is a solution; keep existing systems the user named.
3. Show each slice with its outcome and why it ships alone. `accept-split` creates
   `work/<group>/FEAT-NNN/`, adds a new group to the work order (a new group always gets its
   goal) and refuses while a blocking question on the idea is open. Each feature gets its
   milestone when it is written (`new_feature.py --milestone`).
4. The foundation is not part of this split. When `foundation.py analyze` reports missing
   pieces (at any depth), it gets its own split, FEAT-000 in group `foundation`, after the
   user confirmed which pieces they want (who reserves it, and "decide later":
   `_shared/references/foundation.md`).

## Existing baseline

When the project already runs capabilities under its own IDs, start from its legacy register:
`scripts/baseline.py import-register`, `propose-grouping`, then per group `reserve` (legacy IDs
stay aliases) and `brief`. Record the owner's decision with
`record.py accept-split --from-register <group>`. Still run Discover on any group whose
purpose is unclear.

## Consumer check before the split

Could a developer estimate each slice, and could a tester describe one success and one
failure? Each "no" means the slice is not clear yet: ask, or reslice.

## Gotchas

- A screen is not a problem; naming an API is not an outcome.
- A tool the user already runs belongs in Today or Constraints, and it is not leakage.
- Pasted proposals mix evidence with an unapproved solution; separate them.
- Never fill a section to make it look complete. `Unknown — open question` is honest and fine.
- Neither your recommendation nor a confident synthesis authorizes a split; only the owner.
