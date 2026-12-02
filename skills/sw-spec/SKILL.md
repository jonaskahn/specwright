---
name: sw-spec
description: Writes or amends feature story drafts and compact cards with concrete Given/When/Then criteria, worked business rules, measurable NFRs and Dev/QA checks; hands drawing to sw-draw. Use when asked to spec an accepted FEAT, add a boundary criterion, revise a story, apply a recorded CR, or spec several reserved features at once (one parallel worker each). Do NOT use for shaping an unaccepted idea (use sw-shape) or publishing a draft (use sw-publish).
---

# sw-spec

Write the story contract: concrete criteria, worked rules, measurable NFRs, a picture when needed.

Rules: `_shared/references/kernel.md` (read once per session). Artifacts follow
`_shared/references/agent-style.md`.

## Writes

`02-drafts/FEAT-NNN.story.md` and card, BR and BO cards (`record.py br new` / `bo new`), Q records and
reservations via scripts, RTM draft columns via the trace capability.

## Steps

0. Existing behaviour (an analysis file exists, or the request changes, fixes or completes a
   feature): follow `references/change-fix.md` — version 1 from confirmed rows, then a change or
   fix story bound to its target (`scripts/merge.py base`, `check`). Shipping and merging: same file.
1. Resolve scope. Idea with no agreed purpose → sw-discover; unaccepted split → sw-shape.
   After `new_story.py`, rebuild the graph (`graph.py build`) before `graph.py context`.
   Read the idea brief the feature came from (`01-analysis/ideas/`) and its Q/DEC records:
   existing systems, constraints and decisions made in discovery live there. Run `_shared/scripts/graph.py context FEAT-NNN`;
   read its answers, decisions and sources. Cite with `cite.py stamp`.
2. Before writing, play the story back in the chat: its purpose (and the pain it removes), the
   criteria with real values, the rules, what is out of scope. Ask every open point (one or two
   per turn, with a recommendation); write nothing until the user confirms the play-back.
   New: `scripts/new_story.py --scope-root <project> --scope <S> --reserved FEAT-NNN`.
   Resume: edit the draft. Published story: stop unless a current snapshot and a CR exist.
3. Visual references: `graph.py neighbors FEAT-NNN --dir in --rel supports` (and its epic);
   list each ASSET in `assets:` and UI/UX Visuals with the AC it shows.
4. Open the Goal with its one-sentence purpose (actor, situation, result) and the pain from the
   idea brief it removes. `new_story.py --reserved` fills `epic:` and `idea:` from the accepted
   split; a story that removes no named pain is not ready.
   Fill all twelve sections in template order; empty → `None — <reason>`. ACs: as many as the
   purpose needs, each `- **Given** / **When** / **Then**` with concrete values; happy path,
   every rule branch, boundaries, errors. Every clause comes from a source, an answered Q or a
   DEC; never invent a number. Rules: key numbers + one worked example; give a rule an ID only through
   `_shared/scripts/record.py br new --title ... --text ... --example ... --feat FEAT-NNN` (next free
   `BR-NNN`, a lint-clean card, and the story's `br:` updated without changing its hash); NFR: metric,
   threshold, load, method, only when a source or the owner states it. AC IDs never reused.
   `links:` holds real https URLs when they exist; it may stay empty until publish.
5. Illustration: load `../sw-draw/SKILL.md` for this feature, follow it, then continue here.
6. Clarity gate (`_shared/references/clarity-gate.md`): something unclear while writing → stop
   that part, ask (`record.py q new`), continue once answered. Never write an Unknown, a
   placeholder or a `[NEEDS CLARIFICATION]` marker (L-014 blocks it at every gate). Purpose
   unclear → hand back to sw-discover; slice unclear → sw-shape.
7. Before an accepted change to an existing draft: `record.py backup 02-drafts/<file>`.
8. `scripts/spec_hash.py --scope-root <project> --stamp FEAT-NNN`; `scripts/card_gen.py <story>`.
9. Several reserved features → one worker per FEAT (`references/parallel-spec.md`).

## Stop when

Ambiguous scope; amendment without CR or snapshot; any unanswered question; conflicting policy.

## Finish

Run `_shared/scripts/finish.py --skill sw-spec --subject "<FEAT-NNN> story" --cwd <project>` (add `--item` per named
item, `--until <station>` if the user set a limit; a clean draft is submitted to review by the hand-off, not by editing its status). Act on `handoff.mode`: `continue` →
print `say`, apply `transitions`, load `../<next_skill>/SKILL.md` now; `repair` → fix lint once,
rerun with `--repaired`; `confirm` → ask once; `stop` → ask what `waiting` needs; `done` → report.

## Load only when

| Need | File |
| --- | --- |
| Writing ACs | references/ac-writing.md; references/ears.md |
| Everything clear before review: asking as you go, gates, conflicts | _shared/references/clarity-gate.md |
| Rules, decision tables | references/business-rules.md |
| NFR thresholds | references/nfr-defaults.md |
| Drawing (chip says needs or check) | ../sw-draw/SKILL.md |
| Several features at once | references/parallel-spec.md |
| Gherkin export | scripts/export_feature.py --help |
| Foundation story (structure, lint, format, coverage, CI, AGENTS.md) | _shared/references/foundation.md; _shared/scripts/foundation.py --help |
| Design set for a UI codebase with mockups (DESIGN.md, docs/design/) | _shared/references/design-docs.md; `foundation.py design-check` |
| Version 1, change, fix, ship, merge | references/change-fix.md; scripts/merge.py --help |
| A step above is unclear or a script errors | references/procedure.md |
