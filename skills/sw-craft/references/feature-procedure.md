# sw-craft procedure — features and tasks

Load only when a SKILL.md step is unclear or a script errors. Kernel rules are not repeated.

## Procedure

1. Resolve scope before writing: explicit scope, qualified ID, project path, flat
   manifest, otherwise ask. Read existing evidence first. Decide new, resume or amendment
   from files, not memory. An unaccepted idea goes to sw-craft. Reserve no FEAT before the
   owner accepts the split (`_shared/references/governance.md`). For the chosen item run _shared/scripts/graph.py context.
   Read its answered questions, decisions, pending amendments and cited sources first.
   Cite with `cite.py stamp`, never retyped quotes.
2. Amendment of published content: start from the latest tracker snapshot from normal
   ingestion, never the stale local draft or an overwritten snapshot. Require a real CR-NNN
   (affected IDs, proposed change, Dev/QA impact). Without both, stop. Before its first call,
   name the session tool or CLI that supplies tracker-read or tracker-search, else pasted
   issue content (`_shared/references/capabilities/remote.md`). If reads are unavailable, ask for pasted issue
   content, mark unread fields UNKNOWN and claim no verified baseline. Never write to a tracker.
3. Before applying any accepted requirement change, preserve the current artifact with
   `_shared/scripts/record.py backup work/<group>/FEAT-NNN/<file>`. Then increment its content
   revision with the real edit. Impacts proposed by ingestion never increment revisions.
4. A catalogue feature is compiled, not copied from the template. Run
   `scripts/compile_feature.py split`, then `record.py accept-split --proposal`, then
   `scripts/compile_feature.py compile` (or `new_feature.py --reserved FEAT-NNN --from SRC-NNNN
   --legacy Fxx.yy --bo BO-NNN`). It keeps the reserved ID, title and aliases, writes the
   coverage map, and refuses overwrite. Create a feature with no catalogue id with
   `scripts/new_feature.py --scope-root --scope --summary` (`--feature` asserts the expected
   next ID; `--reserved FEAT-NNN` keeps an ID already reserved, for example from a legacy
   register). It copies `assets/jira-feature.md`. Exit 0 created, 1 invalid or conflict, 2
   invocation or file error; a warning names any open blocking question. Resume an existing
   draft by editing it, never by reallocating.
5. Collect visual references first: every mockup, Figma link, screenshot or diagram the
   project holds for this feature (asset kinds in `_shared/references/asset-kind.md`).
   Run `_shared/scripts/graph.py neighbors FEAT-NNN --dir in --rel supports`, then the same for
   its idea. Keep the figma, mockup, image and diagram assets. List each ASSET id
   in the `assets:` front matter and in the UI/UX Visuals list (line format in assets/jira-feature.md),
   with the AC or state it shows. Open local images and take UI states from what they show.
   An unclear or missing state becomes a Q record, not an invented state. Quote a link, never
   fetch it. Lint rules L-066 and L-067 check this. Edit the compiler's wording and answer
   its Q records. Do not add an acceptance criterion, rule or NFR that has no coverage row.
   Fill a feature with no catalogue id from the template, in section order. Goal and
   Acceptance criteria are required; delete any other section that would only say None. Write ACs per references/ac-writing.md:
   as many as the purpose needs, with concrete inputs and observable outputs: happy path,
   every rule branch, boundaries, enumerated errors. Write each as a
   bulleted list with the keywords in bold (`- **Given** …`, `- **When** …`, `- **Then** …`;
   layout in that file). Derive each clause from the agreed Purpose and your analysis. Its
   facts cite a source, an answered Q or a DEC. A missing fact stays `[NEEDS CLARIFICATION: Q-NNN]` and
   goes back to the owner before review. AC IDs stay stable. New
   numbers exceed every number used for this FEAT. Withdrawn IDs stay as tombstones, for
   example "~~AC-001-4~~ withdrawn — CR-001".
6. Rules and quality: a rule sentence may use an EARS pattern (references/ears.md). Policy per
   references/business-rules.md (key numbers inline, an example or a criterion that names each rule, complete
   decision table for multiple conditions). A catalogue feature takes an NFR only when the
   source states it for that feature. A feature with no catalogue id follows
   references/nfr-defaults.md (proposed thresholds need stakeholder agreement).
7. Illustration, once the criteria exist. A feature that needs a picture
   gets one, drawn as SVG and shown inside the feature; a link to a file is not enough. Run
   `scripts/illustration_check.py FEAT-NNN` and act on the chip (definitions in
   references/illustration-need.md):
   - **needs illustration**: draw and embed. Pick a type from references/type-picker.md
     (behaviour-dominant: references/semantic-patterns.md first), read its references/type-*.md
     (a type this build lacks → nearest listed type or a paragraph), write the JSON spec to
     `work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.json` with the feature's AC and BR IDs in `spec_ids`.
     At the project's first picture the person picks a style (`scripts/drawing_style.py show`, then
     references/style.md, "Who chooses"); it never holds the work up. Render
     `scripts/render_diagram.py work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.json work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.svg`
     (exit 3: keep the paragraph; exit 4: shorten or split, then render again; --list-types;
     contract references/style.md, motion references/motion.md). Check the SVG with scripts/check_borders.py and
     scripts/check_offline.py, then
     `scripts/embed_diagram.py FEAT-NNN work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.svg --scope-root <project> --alt "<what it shows, AC ids>"`.
     It lists the picture under UI/UX Visuals, puts the image line under it and restamps the hash.
     At most two pictures per feature, each answering a different question. HTML is an optional
     companion for a type whose data table matters, never the only file.
   - **check illustration** (advisory): draw the smallest fitting
     type (flowchart, state or sequence), or dismiss with one line of reason
     (`scripts/illustration_check.py FEAT-NNN --dismiss "reason"`, front matter only, hash stays).
     Redraw a picture that cites a withdrawn or missing ID.
   - **illustrated**: leave the picture. When the line `not embedded:` appears, run
     `embed_diagram.py` for it. A line `image not found:` means fix the path.
   - **no illustration**: keep the paragraph.
   - **ON REQUEST** (`agents`): draw nothing unasked; a request follows references/draw-on-request.md.
   - **Approved feature** (accepted, published or ready-for-dev): draw the picture, never edit the
     feature. `embed_diagram.py` refuses (exit 3); report "picture drawn at <path>; embedding changes
     the hash, so it goes through a change request".
   The picture restates the criteria and rules and adds none: a fact only the drawing shows is
   a defect.
8. Ask about unknowns (limits: `_shared/references/stop-and-ask.md`). An answer given now is
   the text it changes, plus one row of the feature's `## Decisions` table when that text does not
   show it. A detail you chose yourself is one bullet under `## Check before you accept`, the
   first thing the owner reads: say what you chose and what it changes. An unknown that
   stays open becomes a Q record. A blocking
   question found before drafting sends the feature back to Discover. A draft may hold up to
   three `[NEEDS CLARIFICATION: Q-NNN]` markers, only for non-blocking unknowns found while
   writing, each linked to a real Q. Review accepts none (`references/clarity-gate.md`). If
   more uncertainty remains, narrow scope or go back to Discover.
   Never bury questions in invented "None" values. Unanswered questions stay open; no default
   is written as a rule. Hold dependent work and continue independent items. List unresolved
   Q references in Open questions, non-blocking ones included. Answer every business question
   (blocking or not) before review. Only a question a developer must settle is
   recorded with `--stage dev` and left for sw-forge. Answer a Q record with `record.py q answer`. It
   needs `--amend` or `--no-change` per affected feature and writes the decision back into the
   draft feature (`_shared/references/stop-and-ask.md`).
9. Dev and QA readiness is written to `work/<group>/FEAT-NNN/review/dor.md` when the feature is
   accepted. It is not a section of the feature. Recompute front matter `draft_hash` after
   every body edit with `scripts/spec_hash.py --scope-root --stamp FEAT-NNN` (`--check`
   verifies instead). Front matter is outside the hash, and so is a leftover Identity section.
10. No separate summary: the Goal, the picture and `## Check before you accept` are the short
    version, and `scripts/debate.py pack` shows them to the owner. `scripts/card_gen.py <feature>`
    writes a card file only when someone asks for one.
11. Review prep: read _shared/references/dor.md and run
    `_shared/scripts/sw_lint.py --root <project> --gate review` (exit 20 = blocking findings); fix
    and rerun, also after any embed or picture change. embed_diagram.py already restamps the hash, so `spec_hash.py --check` confirms it.
    A proposed amendment blocks the gate until it is applied or rejected
    (`record.py amend apply`). L-064 and L-065 are warnings and do not block submission. Stay
    draft while blocking Qs or error findings remain. Do not set in-review by editing the
    status: the hand-off applies `submit-review`
    through `../sw-start/scripts/transition.py` (the agent passes the token itself under
    `flow: auto`). It refuses while a business (`stage: spec`) Q is unanswered, blocking or not. Never set
    accepted by hand: `scripts/review.py accept` sets it. No script
    writes ready-for-dev and nobody writes it by hand. It is only read when a feature already
    carries it (`_shared/references/status-map.md`).
12. Gherkin export, when requested: scripts/export_feature.py <feature>.
13. Tasks (per feature, written with it): the feature's `## Tasks` section, outside its hash;
    format in `references/task-format.md`; `chain.py tasks-stamp FEAT-NNN` stamps it and the
    feature's accept confirms it. Every new
    task carries `Status: not-started`. Only sw-forge writes `Evidence:`, when the code
    elsewhere proves a task done. sw-forge checks coverage, never by an edit of the feature's status.
14. Accepted or published feature: change it only through `record.py change` (rule:
    `_shared/references/chain.md`, Changes). `scripts/cr.py check` keeps a CR current. A CR is
    not a proposed AMD: an AMD blocks review until applied or rejected
    (`_shared/references/capabilities/records.md`). A published edit waits for its current CR.

## Several features

Two or more accepted, reserved features of one scope with no feature yet (or several named
drafts) are written as one run, in parallel when the host can (`parallel` setting). Under
`flow: auto` there is no entry question; under `guided` one yes covers the batch
(`references/parallel-spec.md`, Lead). Follow references/parallel-spec.md and
_shared/references/parallel-writers.md: `_shared/scripts/batch.py` claims the items. A worker
writes only its own `work/<group>/FEAT-NNN/FEAT-NNN.*` files. Each item is checked (write
guard, data refresh, shown in the console) as soon as it returns. Questions, trace and lint
are saved once after the run. One feature or an amendment of published content stays outside a
run; a host without sub-agents runs the same loop one item at a time.

## Consumer check

Dev and QA read the feature as the `debate.md` critic does: could they build it and test each
AC without guessing? The DoR (`_shared/references/dor.md`) and the independent review (`_shared/references/governance.md`) are the check. Any "no" means revise or open a Q.

## Stop and ask

Questions follow `_shared/references/stop-and-ask.md`. Stop an amendment without a CR or a current snapshot, and any write with ambiguous scope.
Defaults never resolve conflicting policy or approvals.

## Gotchas

- Parallel workers never touch records, registry, RTM or siblings; the lead does, after the guard passes.
- The tracker wins for published feature text.
- Withdrawn AC numbers stay reserved even when their text no longer ships.
- A performance number without load and a measurement method is not a usable NFR.
- Empty Open questions does not imply PO sign-off; evidence must exist.
