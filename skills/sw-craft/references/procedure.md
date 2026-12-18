# sw-craft procedure — Discover and Shape

Load only when a SKILL.md step is unclear or a script errors. Kernel rules are not repeated.

## Discover

1. Resolve scope before writing: explicit argument, qualified ID, project path, flat
   manifest, then ask. Never guess a write scope.
2. Read everything the user gave (message, files, mockups) and existing Q/DEC records.
3. Create the brief first: copy `assets/idea-brief.md` to `analysis/ideas/IDEA-<slug>.md`
   and fill only what you know. Unknowns stay `Unknown — open question` (write the real Q ID
   only after `record.py q new` returns it). `record.py q new --affects IDEA-<slug>` refuses until this file exists.
4. Run the conversation in `references/discover.md`: one or two questions per turn, each
   with options, consequences and a recommended answer (`references/question-bank.md`).
   An answer given in the talk is one row of the brief's `## Decisions` table. A question
   that stays open or waits for someone not here becomes a Q record (`record.py q new
   --affects IDEA-<slug>`, blocking by default, `--non-blocking` for a detail) with its
   options (`--option`) and the recommended one (`--default <letter> --default-why "…"`);
   its answer goes in with `record.py q answer`. A new question starts `proposed` (asked,
   not yet confirmed as relevant). Every gate counts `proposed` and `open` as open.
5. How to run the talk (mockups, directions, push-back, "not sure" answers, sources as
   material) is in `references/discover.md`, not here. `q answer` already writes the DEC, so
   never add a second one. Record a taken recommendation as
   `analyst-recommended, accepted by the owner` (in the Decisions row or the Q record).
6. Fill the Mockup map: one line per screen that bears on a ranked pain, and one grouped
   "not needed — reason" line for the rest. Run `scripts/discover.py check IDEA-<slug>`:
   fix every error with the owner; talk through every `discuss` point (step 7).
   Then run `scripts/discover.py show IDEA-<slug>` and show the whole brief with its hash. The
   owner agrees to all of it except the slices, not only the card. Lead with the Purpose card
   and the `discuss` points. **Stop for the
   owner's agreement.** On yes: `scripts/discover.py agree IDEA-<slug> --hash <hash shown>
   --by human` (`agent` if you decided alone, `both` if you checked it and the person agreed).
   A later brief edit makes the agreement stale; show and agree again.
7. Each `discuss` point is your recommendation, not the owner's answer. Before asking for
   agreement, handle it as discover.md "When the owner keeps saying 'not sure'" says.
8. Value (how it makes or saves money): at `depth: full` it is a blocking question and
   `discover.py check` fails without it. At `depth: light` it may stay Unknown, said openly.
   Discover ends when the purpose is agreed and no blocking question on the idea is open.

## Shape

1. Propose slices (`references/invest.md`): by default one thin end-to-end slice first, and
   the fewest slices that each ship alone. Then cut milestones: `m1` is the smallest outcome a
   person can use; each next one adds to it. Give each a one-line goal. Fill the Proposed
   slices table, Milestone column included. No FEAT IDs yet. Name the
   group they are worked under: an existing one (`workspace.py group list`) or a new free-text
   name with a one-line goal. One outcome is usually one group. Ask "Accept these features
   and milestones in group <name>?".
2. Name the business objective the features serve when the evidence names one (`--bo BO-001`).
   Otherwise leave `bo:` empty; this is not a blocking question.
3. Optional advisory: `scripts/leakage.py <brief>` flags technology words in Problem and
   Purpose card. Reword what is a solution; keep existing systems the user named.
4. Write the slices into the brief's Proposed slices table (the console lists the idea as
   waiting for its split), then **stop: ask the owner to accept the split.** Show each slice
   with its outcome and why it ships alone.
5. On yes: `record.py accept-split --idea IDEA-<slug> --group '<name>' --goal '<one line>' (a new group always gets its goal)
   --item '<Title|aliases>' ... --dry-run`, then run it. It creates `work/<group>/FEAT-NNN/`
   and adds a new group to the work order. It refuses while a blocking question on the
   idea is open. With `signoff: required` pass the approver's role, name and an https
   evidence URL (exit 3: set up approvers). See `_shared/references/governance.md`.
   Then `../sw-start/scripts/workspace.py milestone add <m> --goal '<outcome>'` per milestone,
   in order. Each feature gets its milestone when it is written (`new_feature.py --milestone`).
6. The foundation is not part of this split. When `foundation.py analyze` reports missing
   pieces (at any depth), the foundation gets its own split, FEAT-000 in group `foundation`,
   after the user confirmed which pieces they want (`_shared/references/foundation.md`). If
   the user wants to decide later, run `foundation.py set --defer`: sw-forge asks before it
   plans the first coding feature.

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
