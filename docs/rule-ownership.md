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
| Role boundary and automatic flow | shared handoff | start routing and craft completion; acceptance ends BA, explicit forge starts Dev; at the Dev boundary start offers a cross-skill menu and the user's choice starts forge |
| Lifecycle and status | shared lifecycle/status-map; schema constants | Transition scripts, board and task progress; eligibility is not authorization |
| Questions and unanswered decisions | shared stop-and-ask | Craft methods supply examples, not alternate defaults; dependent work waits |
| Tasks, field ownership and evidence | shared task-format | craft/forge references are pointers; coverage and progress checks enforce the contract |
| Completion, bounded repair, checkpoint | shared completion/checkpoint | finish.py owns orchestration; no per-worker checkpoint or silently waived gate |
| Trace/registry/data ownership | shared RTM/data contracts; runtime owner tables | Script-enforced columns remain separate from input writers; console never writes data |
| Source-backed ACs, rules and thresholds | craft ac-writing/business-rules/nfr-defaults | Story template and compiler coverage preserve unknowns, examples and stable IDs |
| Parallel writers | shared parallel-writers; craft parallel-spec/extraction contracts | Named substeps, exact allowed files, lead-owned records and guarded writes |
| Illustrations | craft illustration-need/style and selected type schema | Advisory chip never becomes approval permission or a new blocking gate |
| Diagram distribution | bundle map and roster | 10 core, 20 full, 25 parked; package inventories tested, parked content preserved |
| Remote operations | ship publish-protocol/status-sync; shared remote capability | Explicit request, selected levels, current state, exact-plan confirmation, no deletes/forced transitions |
| Read-only console | view procedure | Metadata plus selected local document previews; no stage advancement |
| Authoring and verification | conventions; Makefile | Compact entry points, conditional specialist loads, format/lint then both suites in Docker |

## Consolidation disposition

- The two owned task-format schemas become pointers to the shared union of their rules.
- Obsolete automatic craft-to-forge instructions and examples are replaced by the role boundary.
- The unimplemented builder-profile debate bypass is removed, not implemented.
- Story-only publishing claims are removed; explicitly selected story and task levels remain supported.
- Legacy skill names in evaluations map to their current owners, not new skill folders.
- Calculated delivery states are distinguished from stored task progress; dependencies gate
  execution, not authoring work whose prerequisite story exists.
- Jira REST fallback claims are removed from installed-skill instructions; missing write tools
  still stop at the dry-run. Optional status sync does not authorize forced transitions.
- Full diagram installs contain the ten core and ten extended types. The other 25 remain parked;
  duplicate legacy extras can be removed only after their content exists canonically.
- Shared safety reminders and specialist examples remain where they protect an action.
  No domain policy, numeric threshold, approval or evidence is invented to reduce file count.

## Reading path

Load the requested SKILL (or start for routing), then the files its "Read first" line names:
`kernel.md` always, `station.md` for station skills, `analysis.md` for craft (and start at
intake). Load specialist references at the named need, never just in case. Finish with finish.py; consult completion for repair details and handoff for flow.
Craft acceptance delivers stories/tasks. Forge requires a Dev request. Ship always requires a
publication request and its own fresh confirmation. View remains outside lifecycle advancement.
