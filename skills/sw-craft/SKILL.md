---
name: sw-craft
description: Discovers what the user really needs through conversation, then creates idea briefs, splits and milestones, features, diagrams and tasks, reviews them for owner acceptance, and applies changes to features. Use when the user has a raw idea or mockup, when importing sources, analysing behaviour, shaping ideas, writing or changing features, splitting tasks, drawing diagrams, or reviewing FEAT-001. Runs intake through confirmed tasks unless a station is named. Do NOT use for implementation plans (use sw-forge), publishing to Jira, GitHub or GitLab (use sw-ship), or writing code.
---

# sw-craft

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

The BA role. Phases: intake → as-is → **discover** → shape → features → review → tasks.
Most effort goes into Discover: understand the problem, offer perspectives, push back, and
settle every open question before anything is split. Quality first: nothing is split with a
blocking question open, nothing is accepted with an open question, nothing is built on a
feature that is not accepted. The role ends when the tasks of the features to build are
confirmed. sw-forge starts only when the person asks.

Depth (`../sw-start/scripts/workspace.py governance get`): `light` = discover, clear features,
one critic reviewer, the owner's accept; `full` = the same critic plus the lenses and personas
each feature calls for. Sign-off is optional. No feature skips review without a recorded reason.

Work model (`_shared/references/chain.md`): feature → tasks → plans. Write features one
**group** at a time (the folder `work/<group>/`). Deliver them by **milestone** (when it ships:
`m1`, the smallest usable outcome, first). Free **tags** label anything else. Order inside a
round comes from `depends_on` (features) and `Depends on:` (tasks), never from who finished
first. `_shared/scripts/chain.py status` shows every group, round and feature.
**The BA line never waits for the Dev role** (`_shared/references/kernel.md`, Gates).

Read first, once per session: `_shared/references/kernel.md`, `_shared/references/station.md`, `_shared/references/analysis.md`. Artifacts follow `_shared/references/agent-style.md`.
Every other file only when a step or a table below names it.

## Writes

`inputs/sources/` snapshots and raw copies, `inputs/assets/`, the material profile
(`.metadata/material/`) and its map (`analysis/material/MAP.md`) through `scripts/intake.py`,
`analysis/` (ideas, as-is), `work/<group>/FEAT-NNN/`
(feature, card, tasks, `diagrams/`, `review/`), feature front matter labels (milestone, tags),
`records/` and reservations only via `_shared/scripts/record.py` (`--dry-run` first), registry
rows and RTM columns via scripts. Never an `INDEX.md`: `finish.py` generates every board.

## Steps

Recap before you open a file (kernel.md, Data): `_shared/scripts/recap.py feature FEAT-NNN` (or `task TASK-NNN-N`, `group <name>`); details in `_shared/references/capabilities/knowledge.md`. After you write or change a feature or a plan, write its brief in your own words (tasks, records and snapshots need none): `_shared/scripts/recap.py brief <file> --text "…"`.

Status first and last (kernel.md): the first command on each item is `_shared/scripts/agents.py working <ITEM>... --skill sw-craft --doing "<a few words>"`; the last is Finish, with `--item` for each item.

0. **Existing project.** Before a new feature, changed scope or new source, follow
   `references/repository-context.md`: offer scan / selected material / describe; ask before
   the first scan; reconcile with current items before reserving IDs. When a phase needs
   code, run `scripts/analyze.py roots`; list detected unregistered roots, ask once, then
   `roots --add <path> ...`. No code anywhere is fine. The stack belongs to sw-start: when
   `_shared/scripts/stack.py show` says `missing` and code exists, run sw-start step 5 first.
1. **Intake** (idea text, files, tracker issues, email). Before Discover, import everything the
   user gave or pointed to. When sw-start did not ask, ask once "What material do you have
   for this?" (several picks, "nothing yet" is fine).
   - **More than a few files, or material arriving later: batch intake**
     (`references/intake-batches.md`). `scripts/intake.py preflight <paths>` (whole corpus,
     nothing read), `plan <paths> [--budget N]` (token budget per batch, default 40000), then
     per batch `import`, `template`, read every listed file, `record`. Each batch teaches the
     material profile (categories, tags, topics, glossary, named things, source trust,
     conflict hints, gaps) and rebuilds the rich map (`analysis/material/MAP.md`). **Stop when
     `record` proposes a new category or a merge: the owner decides** (`intake.py category
     confirm|rename|merge|reject`). Repeat until `intake.py next` names no batch, then show
     the map.
   - **A few files:** `scripts/to_md.py <file> --out <project>/inputs/sources/`, and
     `_shared/scripts/store.py` for images.
   - **Every snapshot is scanned** (`scripts/secrets_scan.py`; exit 1 → redact a copy with
     `--redact --out`, ingest it with `--redacted-from <sha256>`).
   - **The map is a picture, never requirements.** Capture cited claims in the same read
     (`claims` in the batch JSON); `record` files them as raw candidates. Run
     `scripts/candidates.py assign` only for snapshots no batch covered. A conflict becomes a Q record
     quoting both sources (`record.py q new --raised-from SRC-…`), never a winner. Changed
     logic in an accepted feature → `scripts/impact.py` saves a proposed impact; the change
     itself goes through Changes, below.
2. **As-is** (code exists, or the request changes, fixes or completes existing behaviour).
   No `inventory.md`, or the user wants an overview → `scripts/analyze.py inventory`; show the
   top candidates and let the user pick. Then `scripts/analyze.py area <keywords>`, read only the
   listed files (docs first, then code and tests, `references/method.md`), and
   `scripts/analyze.py new <FEAT-NNN|slug>`. One Criteria row per observable behaviour; cite
   code with `scripts/analyze.py cite <root>/<path> --lines A-B`. Code-only behaviour:
   Intended = `observed`. Sources disagree → `divergent` plus a Q. Show every row; `confirm
   <target> --confirmed-by-owner` only after the owner confirmed what was shown.
3. **Discover** (`references/discover.md`). Start the brief from `assets/idea-brief.md` at once.
   One or two questions per turn, each with options and a recommended answer
   (`references/question-bank.md`): purpose, people, today's workaround, the worst pain, why
   now, value and appetite, constraints and existing systems, success, the riskiest
   assumption, and **the whole scope wanted now**. Mockups and spec sections are a hypothesis:
   map each to the pain it removes; they never set the split. Offer 2–3 directions (build /
   configure / test first / do less). Push back once where you see a risk. Write each
   answer as a row of the brief's `## Decisions` table; only a question left open becomes a
   Q record (`record.py q new --affects IDEA-<slug>`, `_shared/references/stop-and-ask.md`).
   Never invent a number, user group or non-goal: unknown stays `Unknown — open question`
   (the real Q ID only after `record.py q new` returns it). Run
   `scripts/discover.py check` until no errors; talk through each `discuss` point.
   **Stop: the owner agrees the brief, led by its Purpose card** (`discover.py show
   IDEA-<slug>`, then `discover.py agree IDEA-<slug> --hash <shown> --by <who>`; also from the
   console's "Agree the purpose").
4. **Shape: plan everything, cut milestones.** Split the whole scope into the fewest slices that
   each ship alone, one thin end-to-end slice first (`references/invest.md`). Then cut
   milestones: `m1` is the smallest outcome a person can use; each next one adds to it. Write
   each milestone's goal in one line. Name the group the slices are worked under (an existing
   one from `../sw-start/scripts/workspace.py group list`, or a new name with a one-line goal).
   No FEAT IDs yet. Fill the brief's Proposed slices table, Milestone column included. The
   console then shows the idea as waiting. **Stop: the owner accepts the split and the
   milestones.** On yes: `record.py accept-split --idea IDEA-<slug> --group '<name>' --goal
   '<one line>' --item '<Title|aliases>' --dry-run`, then run (it needs a fresh Purpose
   agreement; `--bo` only when evidence names one). Then `../sw-start/scripts/workspace.py milestone add <m> --goal '<outcome>'`
   per milestone, in order. Programs: each slice belongs to one project; run `accept-split
   --scope <S>` per project under the same group; another project's feature in `needs_contract`
   or `depends_on` (`_shared/references/projects.md`). FEAT-000 is never part of a product
   split (sw-start, foundation), nor are the skeletons (FEAT-001 …, reserved with it). **Right
   after the first product split**, draft each UI skeleton still waiting
   (`_shared/scripts/skeleton.py status` names them): its screen map comes from this split
   (`_shared/references/skeleton.md`). They never hold business features; only
   business **plans** wait for them (sw-forge). A feature in the wrong group: `record.py regroup FEAT-NNN
   --group '<name>'`; in the wrong milestone: `record.py label FEAT-NNN --milestone <m>`.
5. **Features round (parallel).** `_shared/scripts/chain.py gate features` (exit 1 while an
   earlier business group's features are not all accepted; the foundation, skeleton and
   `technical` groups never count). Write every feature of the group in one
   `_shared/scripts/batch.py` run, one worker per feature, as many at once as the host runs. Each starts
   once what it `depends_on` is settled (`references/parallel-spec.md`). Write one feature
   alone directly.
   - **Start.** From `assets/jira-feature.md`: `scripts/new_feature.py --scope-root <project>
     --scope <S> --reserved FEAT-NNN --milestone <m from the slices table> [--tag <tag>]…`.
     Resume a draft by editing it, never by reallocating.
   - **Catalogue feature: compiled, not transcribed.** `scripts/compile_feature.py split`,
     `record.py accept-split --proposal`, then `compile_feature.py compile`; never add a
     criterion, rule or NFR without a row in `FEAT-NNN.coverage.json`.
   - **Content.** Goal and Acceptance criteria always; any other section only when it has content, in canonical order (drop one that would say None). Open with the
     one-sentence purpose. Derive each Given, When and Then from the agreed Purpose and your
     analysis. Every fact in it cites a source (`cite.py stamp`), an answered Q or a DEC. A
     source's proposed solution or NFR is not a requirement until the owner confirms it. A
     rule has one worked example or a Q.
   - **Visuals and links.** `graph.py neighbors FEAT-NNN --dir in --rel supports`; list each
     ASSET in `assets:` and in UI/UX Visuals with the AC it shows. Link dependency lines with
     `_shared/scripts/sw_links.py fix`. Run `scripts/illustration_check.py FEAT-NNN`.
   - **Unknowns** → Q records, back to the owner now; `[NEEDS CLARIFICATION: Q-NNN]` only
     while drafting.
   - **Skeleton feature: generated, not written.** `skeleton.py draft --app <layer> --feat
     FEAT-NNN`. For a UI app fill its `screen-map.md` from the brief, the split and the mockups
     (only screens a feature needs), run `skeleton.py screens-check FEAT-NNN` until clean, then
     `draft` again. The owner accepts the screen map with the feature. With mockups or a design
     set, the draft builds the UI skeleton close to them (shared components, catalogue, layout
     and screens from the design set, a mockup comparison). When it asks for component files
     first: with a named design skill, have the skill draw them (`design_handoff.py brief
     --mode system`); with `self`, write them (`foundation.py design-new --component`). Then
     draft again.
   - **Design handoff** (`_shared/references/design-handoff.md`). UI feature: suggest what
     waits for its pictures, the owner decides (`_shared/scripts/design_handoff.py gate`);
     a design subagent draws from the `brief`, through the named design skill (no subagent:
     run the skill yourself on the same brief, never draw without it); check its `result`;
     `confirm` or `redesign`.
   - **Tasks, same pass.** End the feature with `## Tasks` (`references/task-format.md`);
     it is outside the feature's hash.
   - **Seal.** `scripts/spec_hash.py --scope-root <project> --stamp FEAT-NNN`,
     `_shared/scripts/chain.py tasks-stamp FEAT-NNN` and `scripts/card_gen.py <feature>`.
   - **Clarity gate** (`references/clarity-gate.md`): one clear purpose, ships alone, zero
     open questions or unresolved conflicts, every assumption labelled and owner-accepted.
     Not clear → ask now, or back to Discover.
6. **Review.** No feature named → every row of `graph.py board --station review --format
   json`. Machine gates first: `_shared/scripts/sw_lint.py --gate review` and DoR; a failing
   gate sends the item back to step 5. Independent review (`references/debate.md`):
   one critic, at any depth.
   Add a lens (at most three) or persona (`persona:<role>`, at most two, only from the People
   of the agreed idea brief) only for a real risk, each with a reason
   (`scripts/debate.py lenses` is a hint). `debate.py brief` and `start --lens
   <name>`…; run each reviewer as a separate subagent given only the brief; answer each row as
   the author (`accepted` → fix, `rebutted` → evidence, `open` → Q); the reviewer replies once
   to each rebutted blocker (`debate.py rebuttals`: `withdrawn`, or `holds` with
   evidence); then `seal` and `check`. Show `scripts/debate.py pack`, then ask
   once for the batch: "Finalize FEAT-001 (hash …)? — yes / send back with notes / answer
   Q-…". On the yes: `scripts/review.py accept --draft <file> --scope-id <S> --manifest <m>
   --hash <hash shown> --by human|agent|both` (it refuses without a passing review, at any
   depth, unless `--skip-debate "<reason>"`). The same accept confirms the feature's fresh
   tasks. A
   changed draft after the accept opens a fresh round; the old hash never carries over.
7. **Tasks.** Written in step 5, confirmed by the accept. Tasks changed after it: edit
   `## Tasks`, `_shared/scripts/chain.py tasks-stamp FEAT-NNN`, then `chain.py confirm FEAT-NNN
   --tasks --by human|agent|both`. sw-forge plans only when the person asks.

**Everything stays connected** (`_shared/references/chain.md`). Run `chain.py status` whenever
a decision is made or anything is edited. Every layer keeps the hash of the one above: an
edited feature makes its tasks stale, edited tasks the plans that cover them. A DEC applies to
the features it affects and everything below; update each layer top down and confirm it
again until `chain.py status` shows nothing stale or pending.

## Changes

`record.py change --of FEAT-NNN --title "<the change>" --why "<why>"` reads the state and
picks the path. Rule: `_shared/references/chain.md`, Changes. How: `references/change-fix.md`.

- `draft`, `in-review`: refused with "edit it directly"; edit the feature.
- Accepted, **untouched**: in place, top down; the owner accepts again.
- **Touched**, built, or an as-is version 1: a **nested CR** in `FEAT-NNN/changes/CR-NNN/`.

Content never changes through `return-spec`/`return-review`.

Labels are not changes: `record.py label FEAT-NNN --milestone <m> --add <tag>` in any state.

## Technical concerns

A technical issue (cache, slow query, race, migration, timeout, dependency) is a concern, not a
Q (`_shared/references/concern.md`). Raise it when Discover, Shape, the as-is or a review lens
finds it: `_shared/scripts/record.py concern new --raised-by sw-craft|review --kind <k>
--title "<it>"`. Discuss each concern you raised in that file's five steps, record a DEC,
then `record.py concern decide TC-NNN --outcome <o>`. A builder's concern is information here
(sw-forge discusses it). Cannot judge yet → `concern postpone TC-NNN --touches FEAT-NNN --why
"<unknown>"`; it returns before planning. Outcomes `task` and `feature`: `concern.md`.

## Stop when

The Purpose card, the split and its milestones, the finalize, the tasks confirm, a blocking
question, an open technical concern's outcome (one this station raised), a scope-changing choice, ambiguous scope, registration of code roots, sensitive
retention, leakage that needs the owner's wording, a change request whose base hash is stale.

## Finish

Run `_shared/scripts/finish.py --skill sw-craft --subject "<what changed>" --item FEAT-NNN... --cwd <project>`
and act on its `handoff.mode` (`_shared/references/handoff.md`).
On `done`: report accepted features and confirmed tasks, by milestone. Ask `handoff.ask` with its
`menu` (plan with sw-forge, craft the next feature, or later). Load sw-forge only when the person
picks it. Hand back a problem an earlier step owns (the Purpose card, the split); never work
around it (`handoff.md`, "Hand back").

## Load only when

| Need | File |
| --- | --- |
| Discover: conversation, perspectives, mockups | references/discover.md; references/question-bank.md; scripts/discover.py --help |
| Clear before tasks: blocking vs non-blocking, assumptions, conflicts | references/clarity-gate.md |
| Slicing; optional INVEST table check | references/invest.md; scripts/invest.py check |
| Groups, milestones, tags, rounds, waves, plan coverage, boards | _shared/references/chain.md |
| Any change to a feature; version 1, CR | references/change-fix.md; scripts/merge.py --help; scripts/cr.py --help |
| Advisory technology-word scan | scripts/leakage.py; references/leakage-words.md |
| Legacy register | scripts/baseline.py --help |
| Batch intake: budget, learning order, understanding JSON, categories, learning and filing | references/intake-batches.md; scripts/intake.py --help |
| Importing: converter routes, limits, exit codes; a wiki tree (`wiki_pull.py`, then `bulk_import.py` on its list) | references/router.md; scripts/wiki_pull.py --help; scripts/bulk_import.py --help |
| Candidates, conflicts, multiple snapshots | references/extraction-checklist.md; references/parallel-work.md; references/candidate-contract.md; scripts/candidates.py --help |
| More than one group or feature; what can run in parallel | references/parallel-spec.md; _shared/references/parallel-writers.md |
| Several projects; a feature that needs another project's feature | _shared/references/projects.md |
| Secrets or personal data | references/pii-policy.md |
| Mockups, links, images in a batch | _shared/references/capabilities/assets.md |
| Remote read tools | _shared/references/capabilities/remote.md |
| How to read code for behaviour, statuses, confidence | references/method.md |
| Existing repository docs, root plans, new features and reconciliation | references/repository-context.md |
| Writing ACs, rules, NFR thresholds | references/ac-writing.md; references/ears.md; references/business-rules.md; references/nfr-defaults.md |
| Drawing (chip says needs or check) | references/illustration-need.md; references/type-picker.md; the chosen references/type-<kind>.md |
| Source provenance, original bytes | scripts/provenance.py --help |
| Gherkin export; diagram render and embed | scripts/export_feature.py --help; scripts/render_diagram.py --help; scripts/embed_diagram.py --help |
| A technical concern: discussion, outcomes, technical tasks and features | _shared/references/concern.md |
| Foundation feature (structure, lint, format, coverage, e2e, `make dev`, CI, AGENTS.md) | _shared/references/foundation.md; _shared/scripts/foundation.py --help |
| Skeleton per app (layout, navigation, shared parts; screen map; sign-in boundary) | _shared/references/skeleton.md; _shared/scripts/skeleton.py --help |
| Design set for a UI codebase with mockups (DESIGN.md, docs/design/) | _shared/references/design-docs.md; `foundation.py design-check` |
| Design subagent: who draws, modes, brief, result, design gate | _shared/references/design-handoff.md; _shared/scripts/design_handoff.py --help |
| Debate roles, lenses and personas picked per feature, replies, severity, independence | references/debate.md |
| Formal sign-off evidence | references/approval-evidence.md |
| Gate table | _shared/references/governance.md |
| A step above is unclear or a script errors | the phase's file: discover/shape references/procedure.md; intake references/ingest-procedure.md; as-is references/analyze-procedure.md; features and tasks references/feature-procedure.md; review references/review-procedure.md |
