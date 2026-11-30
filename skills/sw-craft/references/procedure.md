# sw-craft — Discover and Shape procedure

Load this file when a Discover or Shape step in SKILL.md is unclear, a script exits with an
error, or the case is an edge case named below. Kernel rules
(`_shared/references/kernel.md`) are not repeated here.

## Discover

1. Resolve scope before writing: explicit argument, qualified ID, project path, flat
   manifest, then ask. Never guess a write scope.
2. Read everything the user gave (message, files, mockups) and existing Q/DEC records.
3. Create the brief first, by copying `assets/idea-brief.md` to
   `analysis/ideas/IDEA-<slug>.md` and filling only what you know. Unknowns stay
   `Unknown — Q-NNN`. `record.py q new --affects IDEA-<slug>` refuses until this file exists.
4. Run the conversation in `references/discover.md`: one or two questions per turn, each
   with options, consequences and a recommended answer (`references/question-bank.md`).
   Record each with `record.py q new --affects IDEA-<slug>` (blocking by default; add `--non-blocking` for a detail) before asking;
   record the answer with `record.py q answer`. Owner and due date are optional. A new
   question starts `proposed` (asked, not yet confirmed as relevant); `proposed` and `open`
   both count as open for every gate.
5. Map mockups to pains (discover.md, "Mockups are a hypothesis"). Fill the Mockup map.
6. Offer 2–3 directions with trade-offs and a recommendation; push back once where you see a
   risk. Record the choice as a Q and answer it: `q answer` already writes the DEC, so do not
   add a second one.
6a. "Not sure" is not an answer. When the owner takes your recommendation, record it as
   `Assumed (recommended by the analyst, accepted by the owner)` and list it under Riskiest
   assumptions with how it will be checked. A success threshold or a money question the
   owner cannot answer stays visible there; it never silently becomes a rule.
7. Fill the Mockup map (one line per screen) and show the Purpose card with no `Unknown` in its
   first sentence. Stop for the owner's agreement. Discover ends when the purpose is
   agreed and no blocking question on the idea is open.

## Shape

1. Propose slices (`references/invest.md`): default one thin end-to-end slice first, fewest
   slices that each ship alone. Fill the Proposed slices table. No FEAT IDs yet.
2. Name the business objective the epic serves when the evidence names one (`--bo BO-001`).
   When it does not, leave `bo:` empty; this is not a blocking question.
3. Optional advisory: `scripts/leakage.py <brief>` flags technology words in Problem and
   Purpose card. Reword what is a solution; keep existing systems the user named.
4. **Stop: ask the owner to accept the split.** Show each slice with its outcome and why it
   ships alone.
5. On yes: `record.py accept-split --idea IDEA-<slug> --new-epic '<title>' --item
   '<Title|aliases>' ... --dry-run`, then run it. It refuses while a blocking question on the
   idea is open. With `signoff: required` pass the approver's role, name and an https
   evidence URL (exit 3: set up approvers). See `_shared/references/governance.md`.
6. `depth: full` only, and only when code or a repository setup is really missing: add
   `--foundation` for FEAT-000 (`_shared/references/foundation.md`).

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
- Never fill a section to make it look complete. `Unknown — Q-NNN` is honest and fine.
- Neither your recommendation nor a confident synthesis authorizes a split; only the owner.
