# sw-craft procedure — Discover and Shape

Load only when a SKILL.md step is unclear or a script errors. Kernel rules are not repeated.

## Discover

1. Resolve scope before writing: explicit argument, qualified ID, project path, flat
   manifest, then ask. Never guess a write scope.
2. Read everything the user gave (message, files, mockups) and existing Q/DEC records.
3. Create the brief first, by copying `assets/idea-brief.md` to
   `analysis/ideas/IDEA-<slug>.md` and filling only what you know. Unknowns stay
   `Unknown — open question` (write the real Q ID only after `record.py q new` returns it). `record.py q new --affects IDEA-<slug>` refuses until this file exists.
4. Run the conversation in `references/discover.md`: one or two questions per turn, each
   with options, consequences and a recommended answer (`references/question-bank.md`).
   Record each with `record.py q new --affects IDEA-<slug>` (blocking by default; add `--non-blocking` for a detail) before asking,
   with its options (`--option`) and the recommended one (`--default <letter> --default-why "…"`);
   record the answer with `record.py q answer`. Owner and due date are optional. A new
   question starts `proposed` (asked, not yet confirmed as relevant); `proposed` and `open`
   both count as open for every gate.
5. How to run the talk itself (mockups, directions, push-back, "not sure" answers, sources
   as material) is in `references/discover.md`; it is not repeated here. `q answer` already
   writes the DEC, so never add a second one. Record a taken recommendation as
   `analyst-recommended, accepted by the owner`.
6. Fill the Mockup map: a line for each screen that bears on a ranked pain, and one grouped
   "not needed — reason" line for the rest. Run `scripts/discover.py check IDEA-<slug>`:
   fix every error with the owner; talk through every `discuss` point (step 7).
   Then `scripts/discover.py show IDEA-<slug>` and show the whole brief with its hash (the
   owner agrees to all of it except the slices, not only the card). Lead with the Purpose card and the `discuss`
   points. **Stop for the
   owner's agreement.** On yes: `scripts/discover.py agree IDEA-<slug> --hash <hash shown>
   --by human` (`agent` if you decided alone, `both` if you checked it and the person agreed).
   Editing the brief later makes the agreement stale; show and agree again.
7. Each `discuss` point is a recommendation of yours, not the owner's own answer: handle it as
   discover.md "When the owner keeps saying 'not sure'" says before asking for agreement.
8. Value (how it makes or saves money): at `depth: full` it is a blocking question and
   `discover.py check` fails without it; at `depth: light` it may stay Unknown, said openly. Discover ends when the purpose is
   agreed and no blocking question on the idea is open.

## Shape

1. Propose slices (`references/invest.md`): default one thin end-to-end slice first, fewest
   slices that each ship alone. Then cut milestones: `m1` is the smallest outcome a person can
   use, each next one adds to it; give each a one-line goal. Fill the Proposed slices table,
   Milestone column included. No FEAT IDs yet. Name the
   group they are worked under: an existing one (`workspace.py group list`) or a new free-text
   name with a one-line goal; one outcome is usually one group. Ask "Accept these features
   and milestones in group <name>?".
2. Name the business objective the features serve when the evidence names one (`--bo BO-001`).
   When it does not, leave `bo:` empty; this is not a blocking question.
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
   in order; each feature gets its milestone when it is written (`new_feature.py --milestone`).
6. The foundation is not part of this split. When `foundation.py analyze` reports missing
   pieces (at any depth), it gets its own split, FEAT-000 in group `foundation`, after the
   user confirmed
   which pieces they want (`_shared/references/foundation.md`). If the user wants to decide
   later, `foundation.py set --defer`: sw-forge asks before it plans the first coding feature.

## Existing baseline

When the project already runs capabilities under its own IDs, start from its legacy register:
`scripts/baseline.py import-register`, `propose-grouping`, then per group `reserve` (legacy IDs
stay aliases) and `brief`. The owner's decision is recorded with
`record.py accept-split --from-register <group>`. Still run Discover on any group whose
purpose is unclear.

## Consumer check before the split

Could a developer estimate each slice, and could a tester describe one success and one
failure? For each "no", the slice is not clear yet: ask, or reslice.

## Gotchas

- A screen is not a problem; naming an API is not an outcome.
- A tool the user already runs belongs in Today or Constraints, and it is not leakage.
- Pasted proposals mix evidence with an unapproved solution; separate them.
- Never fill a section to make it look complete. `Unknown — open question` (write the real Q ID only after `record.py q new` returns it) is honest and fine.
- Neither your recommendation nor a confident synthesis authorizes a split; only the owner.
