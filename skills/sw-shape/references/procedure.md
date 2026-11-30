# sw-shape — detailed procedure

Load this file only when a step in SKILL.md is unclear, a script exits with an error,
or the case is an edge case named below. SKILL.md is the default path; kernel rules
(`_shared/references/kernel.md`) are not repeated here.

## Procedure

1. Resolve scope before writing: explicit argument, qualified ID, project path, flat
   manifest, then ask. Read the idea brief, its Q/DEC records and named material first.
2. Check the input: `../sw-discover` has produced the brief and the owner agreed its Purpose
   card (`record.py accept-split --idea` will refuse otherwise). Brief missing, purpose unclear,
   or the agreement stale → hand back to sw-discover; do not run discovery here.
3. Propose slices with references/invest.md: the fewest slices that each ship alone, default
   one thin end-to-end slice first. Each gets a verb-first title, one principal actor, an
   outcome, "ships alone: yes/no — why" and hard dependencies, in the brief's Proposed slices
   table. Do not allocate FEAT IDs yet. The older INVEST table under `## Proposed FEAT split`
   (`scripts/invest.py check`) is still accepted, but optional.
4. Optional advisory: `scripts/leakage.py <brief>` flags technology words in Problem and the
   Purpose card (or Smallest valuable outcome in older briefs). Reword what is a proposed
   solution; keep existing systems the user already runs. Never weaken the list to hide a hit.
5. Name the business objective the epic serves (`--bo BO-001`, repeat for more, `ORD:BO-001`
   for another project's) only when the evidence names one; otherwise leave `bo:` empty. This
   is not a question the split waits for. Run scripts/new_epic.py (template assets/epic.md) only when an
   empty epic must exist before the split is accepted.
6. Get the owner's acceptance of the split. Only then run `record.py accept-split --idea
   IDEA-<slug>` (`--dry-run` first): it refuses while the Purpose agreement is missing or stale
   or any question on the idea is unanswered; it reserves the FEAT IDs, keeps legacy IDs as
   aliases, creates or fills the epic and writes one DEC, all in one logged step. With
   `signoff: optional` omit the decider flags. With `signoff: required` pass the approver's
   role and name and an https evidence URL (exit 3: set up approvers). Without acceptance keep
   the proposals as drafts with an open Q. See _shared/references/governance.md.

## Existing baseline

When the project already runs capabilities under its own IDs, start from its legacy register, not
from an idea: scripts/baseline.py import-register, propose-grouping, then per group reserve
(each legacy ID stays an alias; provisional, not an accepted split) and brief (one brief and a
first question: keep each legacy item as one feature or re-split by INVEST). The PO's decision
is recorded with `record.py accept-split --from-register <group>`. A group whose purpose is
unclear goes through sw-discover first.

## Consumer check

Could Dev estimate each slice, and could QA describe one observable success and one
failure? For each "no", the slice is not clear yet: ask, merge or reslice.

## Stop and ask

Ask only what sources do not settle, per `_shared/references/stop-and-ask.md`. Nothing is reserved
until every question is answered.

## Gotchas

- A widget is not a problem; naming an API is not a business outcome.
- An actor's current tool belongs in Actors, not in the solution-free Problem.
- Pasted proposals mix useful evidence with an unapproved solution; separate them.
- A clean word scan proves neither absence of design leakage nor INVEST quality.
- Neither an unanswered default nor a confident synthesis can authorize a split.
