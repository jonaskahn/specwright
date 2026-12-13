# sw-craft — detailed procedure

Load this file only when a step in SKILL.md is unclear, a script exits with an error,
or the case is an edge case named below. SKILL.md is the default path; the rules it reads first
(`_shared/references/kernel.md` and the others its Read line names) are not repeated here.

## Procedure

1. Resolve scope before writing: explicit scope, qualified ID, project path, flat
   manifest, otherwise ask. Read existing evidence first. Decide new, resume or amendment
   from files, not memory. An unaccepted idea goes to sw-craft; reserve no FEAT before the
   owner accepts the split (an approver-backed one only under `signoff: required`; see
   `_shared/references/governance.md`). For the chosen item run _shared/scripts/graph.py context and
   read its answered questions, decisions, pending amendments and cited sources first;
   cite with `cite.py stamp`, never retyped quotes.
2. Amendment of published content: start from the latest tracker snapshot obtained through
   normal ingestion, never the stale local draft or an overwritten snapshot. Require a
   real CR-NNN (affected IDs, proposed change, Dev/QA impact). Without both, stop. Name
   the session tool or CLI that supplies tracker-read or tracker-search before its first call, else pasted
   issue content (`_shared/references/capabilities/remote.md`). If reads are unavailable, ask for pasted issue
   content, mark unread fields UNKNOWN and claim no verified baseline. Never write to a tracker.
3. Before applying any accepted requirement change, preserve the current artifact with
   `_shared/scripts/record.py backup work/<group>/FEAT-NNN/<file>`, then increment its content revision with the real edit.
   Impacts proposed by ingestion never increment revisions.
4. A catalogue feature is compiled, not copied from the template. Run
   `scripts/compile_feature.py split`, then `record.py accept-split --proposal`, then
   `scripts/compile_feature.py compile` (or `new_feature.py --reserved FEAT-NNN --from SRC-NNNN
   --legacy Fxx.yy --bo BO-NNN`). It keeps the reserved ID, title and aliases, writes the
   coverage map, and refuses overwrite. A feature with no catalogue id is created with
   `scripts/new_feature.py --scope-root --scope --summary` (`--feature` asserts the expected
   next ID; `--reserved FEAT-NNN` keeps an ID already reserved, for example from a legacy
   register). It copies `assets/jira-feature.md`. Exit 0 created, 1 invalid or conflict, 2
   invocation or file error; a warning names any open blocking question. Resume an existing
   draft by editing it, never by reallocating.
5. Collect visual references first: every mockup, Figma link, screenshot or diagram the
   project holds for this feature (asset kinds in `_shared/references/asset-kind.md`).
   Run `_shared/scripts/graph.py neighbors FEAT-NNN --dir in --rel supports`, then the same for
   its idea, and keep the figma, mockup, image and diagram assets. List each ASSET id
   in the `assets:` front matter and in the UI/UX Visuals list (line format in assets/jira-feature.md),
   saying which AC or state it shows. Open local images and take UI states from what they show;
   an unclear or missing state becomes a Q record, not an invented state. Quote a link, never
   fetch it. Lint rules L-066 and L-067 check this. Edit the compiler's wording and answer
   its Q records. Do not add an acceptance criterion, rule or NFR that has no coverage row.
   A feature with no catalogue id is filled from the template, in section order; write
   "None — reason" for an intentionally empty section. Write ACs per references/ac-writing.md:
   as many as the purpose needs, with concrete
   inputs and observable outputs; happy path, every rule branch, boundaries, enumerated errors. Write each as a
   bulleted list with the keywords in bold (`- **Given** …`, `- **When** …`, `- **Then** …`;
   layout in that file). Each clause is derived from the agreed Purpose and your analysis; its
   facts cite a source, an answered Q or a DEC; a missing fact stays `unanswered (Q-NNN)` and
   goes back to the owner before review. AC IDs stay stable; new
   numbers exceed every number used for this FEAT; withdrawn IDs stay as tombstones, for
   example "~~AC-001-4~~ withdrawn — CR-001".
6. Rules and quality: sentence syntax per references/ears.md; policy per
   references/business-rules.md (key numbers inline, worked example per rule, complete
   decision table for multiple conditions). A catalogue feature takes an NFR only when the
   source states it for that feature. A feature with no catalogue id follows
   references/nfr-defaults.md (proposed thresholds need stakeholder agreement).
7. Illustration, once the criteria exist and before the card. A feature that needs a picture gets one,
   drawn as SVG and shown inside the feature; a link to a file is not enough. Run
   `scripts/illustration_check.py FEAT-NNN` and act on the chip (definitions in
   references/illustration-need.md):
   - **needs illustration**: draw and embed. Pick a type from references/type-picker.md
     (behaviour-dominant: references/semantic-patterns.md first), read its references/type-*.md
     (a type this build lacks → nearest listed type or a paragraph), write the JSON spec to
     `work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.json` with the feature's AC and BR IDs in `spec_ids`, and render
     `scripts/render_diagram.py work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.json work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.svg`
     (exit 3: keep the paragraph; --list-types; contract references/style.md, motion
     references/motion.md). Check the SVG with scripts/check_borders.py and
     scripts/check_offline.py, then
     `scripts/embed_diagram.py FEAT-NNN work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.svg --scope-root <project> --alt "<what it shows, AC ids>"`.
     It lists the picture under UI/UX Visuals, puts the image line under it and restamps the hash.
     At most two pictures per feature, each answering a different question. HTML is an optional
     companion for a type whose data table matters, never the only file.
   - **check illustration** (advisory): draw the smallest fitting
     type (flowchart, state or sequence), or dismiss with one line of reason
     (`scripts/illustration_check.py FEAT-NNN --dismiss "reason"`, front matter only, hash stays).
     A picture citing a withdrawn or missing ID is redrawn.
   - **illustrated**: leave the picture, but when the line `not embedded:` appears, run
     `embed_diagram.py` for it. A line `image not found:` means fix the path.
   - **no illustration**: keep the paragraph.
   - **Approved feature** (accepted, published or ready-for-dev): draw the picture, never edit the
     feature. `embed_diagram.py` refuses (exit 3); report "picture drawn at <path>; embedding changes
     the hash, so it goes through a change request".
   The picture restates the criteria and rules and adds none: a fact that only the drawing shows
   is a defect.
8. Unknowns become Q records (limits and command: `_shared/references/stop-and-ask.md`). A blocking
   question found before drafting sends the feature back to Discover. A draft may hold up to
   three `[NEEDS CLARIFICATION: Q-NNN]` markers, only for non-blocking unknowns found while
   writing, each linked to a
   real Q; review accepts none (`references/clarity-gate.md`). If more uncertainty remains,
   narrow scope or go back to Discover;
    never bury questions in invented "None" values. Unanswered questions stay open; no default
    is written as a rule. Hold dependent work and continue independent items. List unresolved
    Q references in Open questions, including non-blocking questions. Every business question
    (blocking or not) is answered before review; only a question a developer must settle is
    recorded with `--stage dev` and left for sw-forge. Answer with `record.py q answer`, which
    needs `--amend` or `--no-change` per affected feature and writes the decision back into the
    draft feature (`_shared/references/stop-and-ask.md`).
9. Dev and QA readiness is written to `work/<group>/FEAT-NNN/review/dor.md` when the feature is
   accepted. It is not a section of the feature. Recompute front matter `draft_hash` after
   every body edit with `scripts/spec_hash.py --scope-root --stamp FEAT-NNN` (`--check`
   verifies instead). Front matter is outside the hash. A leftover Identity section is
   excluded too.
10. Card: run scripts/card_gen.py <feature> (--stdout previews) from assets/summary-card.md.
    Exit 0 generated, 1 content invalid, 2 invocation or file error. Summary at most 150
    words, whole card at most 80 lines; Goal's first sentence plus key BR numbers, no AC text.
    Generate it once the embedded picture, when there is one, is already in the feature.
11. Review prep: read _shared/references/dor.md and run
    `_shared/scripts/sw_lint.py --root <project> --gate review` (exit 20 = blocking findings); fix
    and rerun. After any embed or picture change repeat steps 10 and 11 (regenerate the card, lint); the hash
    is already restamped by embed_diagram.py, so `spec_hash.py --check` confirms it. A proposed amendment blocks the gate
    until it is applied or rejected (`record.py amend apply`). L-064 and L-065 are
    warnings and do not block submission. Stay draft while blocking Qs or error findings
    remain. Do not set in-review by editing the status: the hand-off applies `submit-review`
    through `../sw-start/scripts/transition.py` (the agent passes the token itself under
    `flow: auto`), which refuses while a business (`stage: spec`) Q is unanswered, blocking or not. Never set
    ready-to-publish (shown as accepted) or ready-for-dev without sw-craft.
12. Gherkin export, when requested: scripts/export_feature.py <feature>.
13. Tasks (per feature, after every feature of the group is accepted): write
    `work/<group>/FEAT-NNN/FEAT-NNN.tasks.md`; format in `references/task-format.md`. Every new
    task carries `Status: not-started`; `Evidence:` is written only by sw-forge when the code
    elsewhere proves a task done. Coverage is checked by sw-forge, never by an edit of the feature's status.
14. Published feature: never edit it in place. Open a `CR-NNN` (`assets/cr.md`) with the target's
    `base_hash`, a Delta table, Must not change and the proposed wording; `scripts/merge.py
    base|check` keep it current. Distinguish a CR from a proposed AMD: an AMD blocks review until applied or rejected
    (`_shared/references/capabilities/records.md`). A published edit waits for its current CR.

## Several features

Two or more accepted, reserved features of one scope with no feature yet (or several named
drafts) are written as one run, in parallel when the host can (`parallel` setting), as the
default; offer a single pick instead. Follow references/parallel-spec.md and
_shared/references/parallel-writers.md: `_shared/scripts/batch.py` claims the items, a worker
writes only its own `work/<group>/FEAT-NNN/FEAT-NNN.*` files, and each item is settled (write
guard, data refresh, shown in the console) as soon as it returns; questions, trace and lint
are saved once after the run. One feature or an amendment of published content stays outside a
run; a host without sub-agents runs the same loop one item at a time.

## Consumer check

Dev: per AC, are actor, prerequisites, decision rules, dependencies and failure behaviour
clear enough to begin? QA: can each AC become a test with a concrete input and expected
result, including boundary and error rows? Record yes/no per AC with a reason; any "no"
means revise or open a Q. Prose assertion is not test evidence.

## Stop and ask

Questions follow `_shared/references/stop-and-ask.md`. Stop an amendment without a CR or a current snapshot, and any write with ambiguous scope.
Defaults never resolve conflicting policy or approvals.

## Gotchas

- Parallel workers never touch records, registry, RTM or siblings; the lead does, after the guard passes.
- The tracker wins for published feature text; a local card is an index, not an authority.
- An over-long card is rejected, not silently accepted.
- Withdrawn AC numbers stay reserved even when their text no longer ships.
- A performance number without load and a measurement method is not a usable NFR.
- Empty Open questions does not imply PO sign-off; evidence must exist.
