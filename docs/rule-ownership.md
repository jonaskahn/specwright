# Rule ownership

This ledger maps the preserved rule families and their consumers.

Canonical rules are edited in `skills/_shared/` or the owning skill, never in generated
`skills/sw-*/_shared/` copies. Bundle derivation and vendor manifests keep installations complete.
Short warnings at an action boundary are deliberate; full procedures have one owner.

| Rule family | Authoritative owner | Consumers and preservation check |
| --- | --- | --- |
| Runtime root, untrusted input, stable identity | shared kernel; untrusted-content; citation capability | Every SKILL reads kernel first (V140); runtime-root, source and citation validation stay intact |
| Authority, station flow, artifact output | shared station | Station skills (start, craft, forge, ship) read it first; view and explain neither ship nor read it |
| Analysis first, stated intent, discovery offer | shared analysis | craft reads it first; start reads it when intake begins |
| Sign-off modes and current approval | shared governance | craft review/debate and ship preconditions; imported or remembered approval never counts; `agent` confirms only a decision the owner handed over in this session, never a blocking question; `--by` is always given |
| Independent review | shared governance (rule); craft debate (procedure); review scripts | craft, station, handoff, intake and the review checklist point to governance; entry point and checklist point to current pack/hash; explicit recorded skip only |
| BA-only gates: what may hold a feature, an accept or tasks | shared kernel (Gates) | chain, handoff, lifecycle and craft point to it; craft gates read BA state only (design work included); the foundation, skeletons, plans, builds, technical concerns, blocking Dev questions and pending DECs hold the plans of the features they affect, nothing else |
| Design (project design set, screens) | shared design-handoff | BA work drawn in sw-craft at `design/`; never waits for FEAT-000 or the stack lock; FEAT-000 brings the confirmed set into the repo and its plan waits for it |
| Role boundary and automatic flow | shared handoff (The role boundary) | start routing, craft completion, governance, lifecycle and completion point to it; acceptance ends BA, explicit forge starts Dev; at the Dev boundary start offers a cross-skill menu and the user's choice starts forge |
| Tech stack profile | shared stack-advisor; sw-start step 5 | sw-start detects and confirms it at setup; sw-forge runs the advisor and locks it when planning is blocked on it; sw-craft only reads it |
| Lifecycle and status | shared lifecycle/status-map; schema constants | Transition scripts, board and task progress; eligibility is not authorization; an incomplete transaction blocks its target only |
| Questions and unanswered decisions | shared stop-and-ask (question limits included) | Craft methods supply examples, not alternate defaults; every other file points to its limits; a business question holds its feature, a blocking Dev question or pending DEC only the Dev plans of the features it names |
| Changing a feature (in place, nested CR, version 1) | shared chain (Changes); craft change-fix | `record.py change` is the only path for content; lifecycle `return-*` serves untouched features and never edits content; a touched feature keeps its FEAT ID and takes a nested CR; one change is one CR for every feature it reaches, and it alone writes their new text; a change never sets a group's round back |
| Technical concerns | shared concern | Discussed where raised; the BA sees a builder's concern as information only; a station's concern holds the Dev plans of the features it touches, a builder's only its task |
| Tasks, field ownership and evidence | shared task-format | sw-craft and sw-forge name it directly (the two stubs are gone); coverage and progress checks enforce the contract |
| Claims, take-over, plan order | sw-forge scope-gate | forge SKILL.md, forge procedure and chain point to it; short warnings stay local (write nothing before the yes; take over only after that person says yes; write no plan and no code when nothing is ready) |
| Dev question and pending decision | stop-and-ask; kernel (Gates) | chain and scope-gate point to them |
| Skeleton: when offered and reserved | shared skeleton (When) | sw-start step 6 points to it and keeps only "sw-start reserves, sw-craft drafts" |
| Design review of built screens | shared design-handoff (The review of the built screens) | forge SKILL.md, plan-detail, the plan template and craft change-fix point to it; the plan check asks for the DoD line, forge.py and the change request read the saved record; no side is right in advance and the owner picks |
| Who draws; design file layout | shared design-handoff; design-docs | foundation and forge plan-detail point to them |
| Program map | shared projects (Agent files per project) | foundation points to it |
| Discover, Shape and review steps | sw-craft SKILL.md | craft procedure and review-procedure keep only what SKILL.md lacks |
| Parallel worker rules | shared parallel-writers | craft feature-procedure and parallel-spec point to it |
| Clarification markers | shared stop-and-ask (limit of three); craft clarity-gate (none at review) | feature-procedure, ac-writing and parallel-spec point to them |
| Completion, bounded repair, checkpoint | shared completion/checkpoint | finish.py owns orchestration; no per-worker checkpoint or silently waived gate; a checkpoint stages only what its command wrote and fails safely (nothing committed) when a shared file's owner is unclear |
| Trace/registry/data ownership | shared RTM/data contracts; runtime owner tables | Script-enforced columns remain separate from input writers; `rtm.md` is tracked truth in `.metadata/`; console never writes data |
| Source-backed ACs, rules and thresholds | craft ac-writing/business-rules/nfr-defaults | Feature template and compiler coverage preserve unknowns, examples and stable IDs |
| Parallel writers | shared parallel-writers; craft parallel-spec/extraction contracts | Named substeps, exact allowed files, lead-owned records and guarded writes; the guard is progress-aware (a builder's progress writes are not strays); a crash invalidates its target only |
| Illustrations | craft illustration-need/style, draw-on-request and selected type schema | Advisory chip never becomes approval permission or a new blocking gate; a picture on request is drawn in any state, embedded only in a draft or in-review feature, and in `agents` saved only where the person says |
| Diagram distribution | bundle map and roster | 10 core, 20 full, 25 parked; package inventories tested, parked content preserved |
| Remote operations | ship publish-protocol/status-sync; shared remote capability | Explicit request, selected levels, any accepted state, exact-plan confirmation, INTENT/RESULT around every call, no deletes/forced transitions |
| Console | view procedure | Metadata plus selected local document previews; the person-run actions listed in sw-view SKILL.md, each checked by the kit's scripts; the agent never advances a stage or accepts through it |
| Product repo conventions | shared conventions (facts, choice of rules, research); shared foundation (which files, when) | Project rules first, then official pages for the chosen version; a Good and a Bad example per rule; no source in the product file; `repo-check` enforces size, format and the notes |
| Reference pointers | validate.py (V141) | A reference a shipped file names is in that skill's bundle, or the line names the skill that holds it (`station skills: x.md`, `sw-craft x.md`) |
| Authoring and verification | conventions; Makefile | Compact entry points, conditional specialist loads, format/lint then both suites in Docker |

## Consolidation disposition

- The two owned task-format schemas are gone: sw-craft and sw-forge point straight at the shared one.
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
(start, craft, forge, ship) finish with finish.py; sw-view finishes with a report and
sw-explain (kernel only) with its answer. Consult completion for repair details and handoff for flow.
Craft acceptance delivers features/tasks. Forge requires a Dev request. Ship always requires a
publication request and its own fresh confirmation. View remains outside lifecycle advancement.
