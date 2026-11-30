---
name: sw-shape
description: Slices an idea whose purpose the owner already agreed (in sw-discover) into the fewest features that each ship alone, starting with one thin end-to-end slice, and records the owner's split acceptance. Use when asked to split an agreed idea or an epic, decide whether a capability is one story or several, or bring a legacy register into features. Do NOT use for exploring a raw idea or mockup (use sw-discover) or writing acceptance criteria (use sw-spec).
---

# sw-shape

Turn an agreed idea into an accepted feature split: few slices, each with a clear purpose.

Rules: `_shared/references/kernel.md` (read once per session). Artifacts follow
`_shared/references/agent-style.md`.

## Writes

The `Proposed slices` table of `01-analysis/ideas/` briefs, `01-analysis/` epics, records and
reservations only via `_shared/scripts/record.py` (`--dry-run` first).

## Steps

1. Resolve scope. Read the idea brief, its Q/DEC records and named sources.
2. No brief, purpose unclear, or the agreement missing or stale → hand back to sw-discover
   (load `../sw-discover/SKILL.md`); do not run discovery here.
3. Propose the fewest slices that each ship alone (`references/invest.md`): default one thin
   end-to-end slice first; verb-first title, one actor, an outcome, "ships alone" with the
   reason, dependencies. Never one slice per mockup screen. No FEAT IDs yet.
4. Optional: `scripts/leakage.py <brief>` (advisory; existing systems the user runs are not
   leakage).
5. Ask the owner to accept the split (this is the stop). On yes:
   `record.py accept-split --idea IDEA-<slug> --new-epic '<title>' --item '<Title|aliases>' ...
   --dry-run`, then run (`--epic EPIC-NNN` instead of `--new-epic` for an existing epic; `--bo`
   only with evidence; decider flags only under `signoff: required`). It refuses while the Purpose agreement is missing or
   stale, or any question on the idea is unanswered.

## Stop when

Split acceptance; a scope-changing choice; any unanswered question; leakage that needs the owner's
wording.

## Finish

Run `_shared/scripts/finish.py --skill sw-shape --subject "<IDEA or EPIC ids> shaped" --cwd <project>` (add `--item` per named
item, `--until <station>` if the user set a limit). Act on `handoff.mode`: `continue` →
print `say`, apply `transitions`, load `../<next_skill>/SKILL.md` now; `repair` → fix lint once,
rerun with `--repaired`; `confirm` → ask once; `stop` → ask what `waiting` needs; `done` → report.

## Load only when

| Need | File |
| --- | --- |
| Slicing rules; optional INVEST table check | references/invest.md; scripts/invest.py check |
| Clear before the split: every question answered | _shared/references/clarity-gate.md |
| Legacy register as input | references/procedure.md (Existing baseline); scripts/baseline.py --help |
| Empty epic before acceptance | scripts/new_epic.py --help; assets/epic.md |
| Advisory technology-word scan | scripts/leakage.py; references/leakage-words.md |
| The brief's shape | ../sw-discover/assets/idea-brief.md |
| A step above is unclear or a script errors | references/procedure.md |
