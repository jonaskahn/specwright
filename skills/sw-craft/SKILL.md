---
name: sw-craft
description: Discovers what the user really needs through conversation, then creates idea briefs, feature stories, diagrams and tasks, and reviews them for owner acceptance. Use when the user has a raw idea or mockup, when importing sources, analysing behaviour, shaping ideas, writing or changing stories, splitting tasks, drawing diagrams, or reviewing FEAT-001. Runs intake through review unless a station is named. Do NOT use for implementation plans (use sw-forge), publishing to Jira, GitHub or GitLab (use sw-ship), or writing code.
---

# sw-craft

The BA role. Phases: intake → as-is → **discover** → shape → story and tasks → review.
Most of the effort belongs in Discover: understand the problem, offer perspectives, push back,
and settle every open question before anything is split or written as a task. Accept things no
further than the finalize; hand the plan to sw-forge only when the user asks.

Depth (`workspace.py governance show`): `light` = discover, clear stories, the owner's accept;
`full` = adds the independent review: three roles plus the lenses each feature calls for
(skippable only with a recorded reason). The foundation
story is offered at any depth (`_shared/references/foundation.md`).

Work layout (`_shared/scripts/chain.py status` prints it first;
`_shared/references/layout.md`): `layered` runs every step below. `compact` (feature → plan)
differs in four places. Step 3: the split names no epic (`accept-split --item` alone) and no
Epics layer follows. Step 4: each worker also writes the feature's tasks beside its story,
after stamping it (step 6's format; `references/parallel-spec.md`, Compact layout). Step 5: the
finalize shows the tasks too, and one yes accepts the story and confirms its fresh tasks.
Step 6: only for tasks still missing, or changed after the accept. Discover and Shape use the
layout's words too (compact: features, never epic talk; layered: outcomes, then features;
`references/discover.md`). Never switch a layout or move its files here; that is sw-start.

Rules: `_shared/references/kernel.md` (read once per session). Artifacts follow
`_shared/references/agent-style.md`.

## Writes

`sources/` snapshots and raw copies, `analysis/` (ideas, as-is), `epics/`,
`features/FEAT-NNN/`, `tasks/FEAT-NNN/FEAT-NNN.tasks.md` (compact layout:
`features/FEAT-NNN/FEAT-NNN.tasks.md`), `diagrams/`, `records/` and reservations only via
`_shared/scripts/record.py` (`--dry-run` first), registry rows and RTM columns via scripts.

## Steps

0. Existing-project intake: follow `references/repository-context.md` in every state before
   a new feature, changed scope or new source. Offer scan / selected material / describe first;
   ask before the initial scan. Reconcile with current Specwright items before reserving IDs.
   Run `scripts/analyze.py roots` when any phase below needs code. Detected, unregistered
   roots → list them, ask once, then `roots --add <path> ...`. No code anywhere is fine: the
   actual side of an analysis is empty. Also `_shared/scripts/stack.py show`; missing with code
   → `_shared/scripts/stack.py detect --write`, show the layers and ask once, lock on yes
   (`_shared/scripts/stack.py lock --confirm <hash shown>`). The story step reads the same profile.
1. **Intake** (idea text, or files/tracker issues/email). Resolve scope. Collect the material first:
   import everything the user gave or pointed to in sw-start (mockups, documents, tickets, a
   running app, links) before Discover; when sw-start did not ask, ask "What material do you
   have for this?" once, several picks allowed, "nothing yet" is fine. Convert with
   `scripts/to_md.py <file> --out <project>/sources/`; multiple files → `scripts/bulk_import.py
   --batch-id <id> --dry-run`, then run. Scan each snapshot: `scripts/secrets_scan.py
   <snapshot>`; exit 1 → redact a copy (`--redact --out`) and ingest it with
   `--redacted-from <sha256>`. Extract candidate facts and conflicts; a conflict becomes a Q
   record quoting both sources (`record.py q new --raised-from SRC-…`) — never a winner.
   Changed logic in a story → `scripts/impact.py` saves a proposed CR. No requirement edit.
2. **As-is** (code exists, or the request changes, fixes or completes existing behaviour).
   No `inventory.md`, or the user wants an overview → `scripts/analyze.py inventory`; show the
   top candidates, let the user pick. Import missing intended sources first (intake). Then
   `scripts/analyze.py area <keywords>`, read only the listed files (docs first, then code and
   tests, `references/method.md`), and `scripts/analyze.py new <FEAT-NNN|slug>`. One Criteria
   row per observable behaviour; cite code with `scripts/analyze.py cite <root>/<path> --lines A-B`.
   Code-only behaviour: Intended = `observed`. Sources disagree → `divergent` plus a Q.
   Show all rows for owner confirmation; high confidence is evidence, not acceptance.
   `confirm <target> --confirmed-by-owner` only after the owner confirms what was displayed.
3. **Discover** (`references/discover.md`, `references/procedure.md`). Start the brief from
   `assets/idea-brief.md` at once. Talk it through: one or two questions per turn with options
   and a recommended answer (`references/question-bank.md`), covering purpose, people, today's
   workaround, the worst pain, why now, value and appetite, constraints and existing systems,
   success and the riskiest assumption. Treat mockups and spec sections as a hypothesis: map the
   ones that matter to the pain they remove; they never set the split. Offer 2–3 directions (build / configure / test first / do less) and push
   back once where you see a risk. Save each question with `record.py q new --affects
   IDEA-<slug>` (create the brief file first), each answer with `q answer` (it writes the DEC). Never invent a
   number, user group or non-goal: unknown stays `Unknown — open question` (write the real Q ID only after `record.py q new` returns it). `scripts/discover.py check`
   until no errors; talk through each `discuss` point with the owner. **Stop: the owner agrees
   the brief, led by its Purpose card** (`discover.py show IDEA-<slug>`, then `discover.py
   agree IDEA-<slug> --hash <shown> --by <who>`; the hash covers the whole brief except its
   slices).
   Every confirmation records who gave it: `human` (the person said yes), `agent` (you decided
   alone, for example unattended or because the person told you to decide), `both` (you
   checked it and the person said yes). Never record `human` for a yes the person did not give.
   **Shape.** Propose the fewest slices that each ship alone, default one thin end-to-end
   slice first (`references/invest.md`). No FEAT IDs yet. **Ask the owner to accept the split
   — this is a stop.** On yes: `record.py accept-split --idea IDEA-<slug> --new-epic '<title>' --item
   '<Title|aliases>' --dry-run` (or `--epic EPIC-NNN`), then run
   (it needs a fresh Purpose agreement; `--new-epic`, `--bo` only when evidence names one, decider flags only under `signoff:
   required`). The foundation (EPIC-000 / FEAT-000) is never part of a product split: it is
   its own `accept-split --foundation`, after the user chose which missing pieces they want
   (or `foundation.py set --defer` when they want to decide in sw-forge). It refuses while a
   blocking question on the idea is open.
   **Epics layer.** Write each new epic's outcome, scope and features, show it, and confirm it:
   `_shared/scripts/chain.py confirm EPIC-NNN --by human|agent|both` (this also approves it:
   `draft` → `approved`; later states follow its stories, `_shared/references/status-map.md`). Stories start only when
   the whole layer is confirmed: `_shared/scripts/chain.py gate stories` (exit 1 lists what
   still holds it).
4. **Stories layer (parallel).** Every feature of the confirmed epics is written at once, one
   worker per feature, at most 5 at a time, in dependency waves (`references/parallel-spec.md`,
   story round). One feature alone is written directly. No tasks in this round. An unaccepted
   idea goes back to Shape, above. Existing behaviour → read
   `references/change-fix.md` first (wording changes of a published story: `assets/cr.md`).
   `_shared/scripts/graph.py context FEAT-NNN`; cite with
   `cite.py stamp`. A published story is never edited in place: open a
   `CR-NNN` instead (`references/change-fix.md`). Visual references: `graph.py neighbors
   FEAT-NNN --dir in --rel supports`; list each ASSET in `assets:` and in UI/UX Visuals with
   the AC it shows. A catalogue feature is compiled, not transcribed:
   `scripts/compile_story.py split`, then `record.py accept-split --proposal`, then
   `scripts/compile_story.py compile` (or `new_story.py --reserved --from --legacy --bo`).
   An older story is rewritten with `_shared/scripts/fm_migrate.py`. Dependency lines are
   linked with `_shared/scripts/sw_links.py fix`.
   Edit the compiler's wording and answer its Q records. Do not add an acceptance criterion,
   rule or NFR that has no row in `FEAT-NNN.coverage.json`; when your analysis finds a need the
   compiled sources miss, add a coverage row with its Q or DEC instead of leaving it out. A story with no catalogue id
   starts from `assets/jira-story.md` via `scripts/new_story.py --scope-root <project>
   --scope <S> --reserved FEAT-NNN`. Fill the canonical sections in order; an empty section
   is `None — reason`. Resume an existing draft by editing it, never by reallocating.
   Start the story with its one-sentence purpose. ACs: as many as the purpose needs. Each
   Given, When and Then is derived from the agreed Purpose and your analysis; every fact in it
   cites a source, an answered Q or a DEC. A source's proposed solution is not a requirement
   until the owner confirms it. A rule has one worked example or a Q. An NFR is attached only
   when the owner confirms it (a source may propose it; cite it). `links:`
   may stay empty.
   `scripts/illustration_check.py FEAT-NNN`; unknowns → Q records, back to the owner now;
   `[NEEDS CLARIFICATION: Q-NNN]` markers only while drafting (review accepts none); `record.py backup features/FEAT-NNN/<file>` before an
   accepted change. `scripts/spec_hash.py --scope-root <project> --stamp FEAT-NNN` writes
   front matter `draft_hash`; `scripts/card_gen.py <story>`.
   **Clarity gate** (`references/clarity-gate.md`): one clear purpose, ships alone, zero open
   questions, zero unresolved conflicts, every assumption labelled and owner-accepted. Not
   clear → ask now, or send it back to Discover. Then review (step 5).
5. **Review (automatic).** No feature named → every row of `graph.py board --station review
   --format json`. Machine gates first: `_shared/scripts/sw_lint.py --gate review`, DoR; a
   failing gate sends the item back to the story step. `depth: light`: show purpose, criteria
   and hash, then ask for the yes below (no debate). `depth: full`: the independent review
   (`references/debate.md`):
   `scripts/debate.py lenses` suggests extra reviewers from what this feature is about (security,
   money, privacy, `domain:<field>` …, never a fixed list per project kind); choose up to three
   and say why. `scripts/debate.py brief` and `start` (with `--lens <name>` for each); run the
   reviewers (critic, builder, tester, plus one per lens) as
   separate subagents given only the brief; record their rows, answer each as the author
   (`accepted` → fix the draft, `rebutted` → evidence, `open` → Q record); round 2 seals and
   checks. At full depth only an explicit `--skip-debate "<reason>"` records an exception. Show `scripts/debate.py pack`, then ask once for the batch:
   "Finalize FEAT-001 (hash …)? — yes / send back with notes / answer Q-…". On the yes:
   `scripts/review.py accept --draft <file> --scope-id <S> --manifest <m> --hash <hash shown>
   --by human|agent|both`
   (at full depth it refuses without a passing debate check; `--skip-debate "<reason>"` is
   recorded).
   `signoff: required`: `verify`, then `promote`. A changed draft after the finalize opens a
   fresh round; the old hash never carries over. Accepting also records the epic hash the
   story was built on and the decisions it has taken in.
6. **Tasks layer (parallel).** Only when every story of the batch is accepted:
   `_shared/scripts/chain.py gate tasks`. Then one worker per feature writes
   `tasks/FEAT-NNN/FEAT-NNN.tasks.md` at once, at most 5 at a time
   (`references/parallel-spec.md`, tasks round; `references/task-format.md`): `TASK-<n>-<k>`,
   one `[layer]` prefix, one outcome, ordered `Do:` steps and `Depends on`, no file names (those
   are the plan's), the story's
   `draft_hash` as `spec_hash`. Show the tasks and confirm each feature's set:
   `_shared/scripts/chain.py confirm FEAT-NNN --tasks --by human|agent|both`. When
   `chain.py gate plans` passes, the batch is ready for sw-forge; sw-forge refuses earlier.

**Everything stays connected** (`_shared/references/chain.md`). Run
`_shared/scripts/chain.py status` whenever a decision is made or anything is edited. Every
layer keeps the hash of the one above it: an edited epic makes its stories stale, an edited
story its tasks, edited tasks their plan. A decision (DEC) at any stage applies to the items
it affects and everything below them: update each layer from the top down, confirm it again
(confirming records the decision), until status shows nothing stale or pending.

## Change requests

A story that was never published is edited in place. A published story changes only through a
`CR-NNN` record (`assets/cr.md`): `base_hash` of the target, a Delta table, Must not change,
and the wording. `scripts/merge.py base|check` keep it true. Apply it with `scripts/merge.py
ship` once every AC row verifies; `scripts/merge.py finish` copies the wording, bumps the
target version and returns it to review.

## Stop when

The Purpose card, split acceptance, the finalize, a blocking question, a scope-changing choice,
ambiguous
scope, registration of code roots, sensitive retention, leakage that
needs the owner's wording, an uncurrent CR. The hand-off to sw-forge is never automatic.

## Finish

Run `_shared/scripts/finish.py --skill sw-craft --subject "<what changed>" --cwd <project>`.
Follow `_shared/references/handoff.md` for item selection, limits and every `handoff.mode`.
On `done`: Report accepted stories and tasks. Say "Say **forge** to plan FEAT-001." Never load sw-forge automatically.

## Load only when

| Need | File |
| --- | --- |
| Discover: conversation, perspectives, mockups | references/discover.md; references/question-bank.md; scripts/discover.py --help |
| Clear before tasks: blocking vs non-blocking, assumptions, conflicts | references/clarity-gate.md |
| Slicing; optional INVEST table check | references/invest.md; scripts/invest.py check |
| Advisory technology-word scan | scripts/leakage.py; references/leakage-words.md |
| Empty epic before acceptance; legacy register | scripts/new_epic.py --help; scripts/baseline.py --help; assets/epic.md |
| Importing: converter routes, limits, exit codes | references/router.md; scripts/wiki_pull.py --help |
| Candidates, conflicts, multiple snapshots | references/extraction-checklist.md; references/parallel-work.md; references/candidate-contract.md; scripts/candidates.py --help |
| More than one epic or feature; what can run in parallel | references/layered-writing.md |
| Secrets or personal data | references/pii-policy.md |
| Mockups, links, images in a batch | _shared/references/capabilities/assets.md |
| Remote read tools | _shared/references/capabilities/remote.md |
| How to read code for behaviour, statuses, confidence | references/method.md |
| Existing repository docs, root plans, new features and reconciliation | references/repository-context.md |
| Writing ACs, rules, NFR thresholds | references/ac-writing.md; references/ears.md; references/business-rules.md; references/nfr-defaults.md |
| Drawing (chip says needs or check) | references/illustration-need.md; references/type-picker.md; the chosen references/type-<kind>.md |
| Source provenance, original bytes | scripts/provenance.py --help |
| Gherkin export; diagram render and embed | scripts/export_feature.py --help; scripts/render_diagram.py --help; scripts/embed_diagram.py --help |
| Foundation story (structure, lint, format, coverage, CI, AGENTS.md) | _shared/references/foundation.md; _shared/scripts/foundation.py --help |
| Design set for a UI codebase with mockups (DESIGN.md, docs/design/) | _shared/references/design-docs.md; `foundation.py design-check` |
| Version 1, change, fix, ship, merge, CR | references/change-fix.md; scripts/merge.py --help; scripts/cr.py --help |
| Debate roles, lenses picked per feature, rounds, severity, independence | references/debate.md |
| Formal sign-off evidence | references/approval-evidence.md |
| Gate table by sign-off mode | _shared/references/governance.md |
| Several features in one station | _shared/references/parallel-writers.md; references/parallel-spec.md |
| Hand-off details, stop rules; transitions | _shared/references/handoff.md; _shared/references/lifecycle.md |
| Compact layout: stations, gates; conflicts a layout switch left | _shared/references/layout.md |
| A step above is unclear or a script errors | references/procedure.md; references/story-procedure.md; references/review-procedure.md; references/ingest-procedure.md; references/analyze-procedure.md |
