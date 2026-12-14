# Rule ownership

This ledger maps the preserved rule families and their consumers.

Canonical rules are edited in `skills/_shared/` or the owning skill, never in generated
`skills/sw-*/_shared/` copies. Bundle derivation and vendor manifests keep installations complete.
Short warnings at an action boundary are deliberate; full procedures have one owner.

| Rule family | Authoritative owner | Consumers and preservation check |
| --- | --- | --- |
| Runtime root, untrusted input, stable identity | shared kernel; untrusted-content; citation capability | Every SKILL reads kernel first (V140); runtime-root, source and citation validation stay intact |
| Authority, station flow, artifact output | shared station | Station skills (start, craft, forge, ship) read it first; view and proof neither ship nor read it |
| Analysis first, stated intent, discovery offer | shared analysis | craft reads it first; start reads it when intake begins |
| Sign-off modes and current approval | shared governance | craft review/debate and ship preconditions; imported or remembered approval never counts |
| Independent review | craft debate; review scripts | Entry point and checklist point to current pack/hash; explicit recorded skip only |
| BA-only gates: what may hold a feature, an accept or tasks | shared kernel (Gates); chain | Craft gates read BA state only; the foundation, skeletons, plans, builds, technical concerns, Dev questions and pending DECs hold the plans of the features they affect, nothing else |
| Role boundary and automatic flow | shared handoff | start routing and craft completion; acceptance ends BA, explicit forge starts Dev; at the Dev boundary start offers a cross-skill menu and the user's choice starts forge |
| Lifecycle and status | shared lifecycle/status-map; schema constants | Transition scripts, board and task progress; eligibility is not authorization; an incomplete transaction blocks its target only |
| Questions and unanswered decisions | shared stop-and-ask | Craft methods supply examples, not alternate defaults; a business question holds its feature, a Dev question or pending DEC only the Dev plans of the features it names |
| Changing a feature (in place, nested CR, version 1) | shared chain (Changes); craft change-fix | `record.py change` is the only path for content; lifecycle `return-*` serves untouched features and never edits content; a touched feature keeps its FEAT ID and takes a nested CR; a change never sets a group's round back |
| Technical concerns | shared concern | Discussed where raised; the BA sees a builder's concern as information only; holds the Dev plans of the features it touches |
| Tasks, field ownership and evidence | shared task-format | craft/forge references are pointers; coverage and progress checks enforce the contract |
| Completion, bounded repair, checkpoint | shared completion/checkpoint | finish.py owns orchestration; no per-worker checkpoint or silently waived gate; a checkpoint stages only what its command wrote and fails safely (nothing committed) when a shared file's owner is unclear |
| Trace/registry/data ownership | shared RTM/data contracts; runtime owner tables | Script-enforced columns remain separate from input writers; console never writes data |
| Source-backed ACs, rules and thresholds | craft ac-writing/business-rules/nfr-defaults | Feature template and compiler coverage preserve unknowns, examples and stable IDs |
| Parallel writers | shared parallel-writers; craft parallel-spec/extraction contracts | Named substeps, exact allowed files, lead-owned records and guarded writes; the guard is progress-aware (a builder's progress writes are not strays); a crash invalidates its target only |
| Illustrations | craft illustration-need/style and selected type schema | Advisory chip never becomes approval permission or a new blocking gate |
| Diagram distribution | bundle map and roster | 10 core, 20 full, 25 parked; package inventories tested, parked content preserved |
| Remote operations | ship publish-protocol/status-sync; shared remote capability | Explicit request, selected levels, current state, exact-plan confirmation, no deletes/forced transitions |
| Console | view procedure | Metadata plus selected local document previews; person-run actions (answer a question, accept, confirm tasks, set task status, move a feature), each checked by the kit's scripts; the agent never advances a stage through it |
| Authoring and verification | conventions; Makefile | Compact entry points, conditional specialist loads, format/lint then both suites in Docker |

## Consolidation disposition

- The two owned task-format schemas become pointers to the shared union of their rules.
- Obsolete automatic craft-to-forge instructions and examples are replaced by the role boundary.
- The unimplemented builder-profile debate bypass is removed, not implemented.
- Feature-only publishing claims are removed; explicitly selected feature and task levels remain supported.
- Legacy skill names in evaluations map to their current owners, not new skill folders.
- Calculated delivery states are distinguished from stored task progress; dependencies gate
  execution (a task waits for the tasks it names, a plan for the features it depends on being
  done or settled). Authoring waits only on BA work: a feature's tasks wait until every
  feature it depends on has tasks, never for a plan or code. The BA line never waits for the
  Dev line.
- The increment path (a new feature carrying a change to a touched feature) and the foundation-
  first rule for business features are removed: a touched feature takes a nested CR under its own
  FEAT ID, and the foundation holds business plans only.
- Jira REST fallback claims are removed from installed-skill instructions; missing write tools
  still stop at the dry-run. Optional status sync does not authorize forced transitions.
- Full diagram installs contain the ten core and ten extended types. The other 25 remain parked;
  duplicate legacy extras can be removed only after their content exists canonically.
- Shared safety reminders and specialist examples remain where they protect an action.
  No domain policy, numeric threshold, approval or evidence is invented to reduce file count.

## Reading path

Load the requested SKILL (or start for routing), then the files its "Read first" line names:
`kernel.md` always, `station.md` for station skills, `analysis.md` for craft (and start at
intake). Load specialist references at the named need, never just in case. Station skills
(start, craft, forge, ship) finish with finish.py; sw-proof finishes with a checkpoint and
sw-view with a report. Consult completion for repair details and handoff for flow.
Craft acceptance delivers features/tasks. Forge requires a Dev request. Ship always requires a
publication request and its own fresh confirmation. View remains outside lifecycle advancement.
