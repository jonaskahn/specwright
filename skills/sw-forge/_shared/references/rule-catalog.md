# Rule catalog

`_shared/scripts/sw_lint.py` checks decidable contracts only; wording quality stays a human
judgment. A finding prints `path:line: L-NNN message`. Pick the gate by what must be true next.

## Gates

| Gate | Exit | Blocks when |
| --- | --- | --- |
| `draft` | 10 | Shape or measurable rules fail. |
| `review` | 20 | The accept path or DoR fails. |
| `publish` | 30 | The publish contract fails. |

Exit 0 pass; 2 usage or unexpected checker failure. No network. A warning never blocks a
gate; the rules marked (warning) below only warn (`WARN_ONLY` in sw_lint.py).

## Rule families

| Family | Rules |
| --- | --- |
| Front matter and identity | L-004 references resolve to definitions, reservations or tombstones; L-001/L-002 name and ID grammar; L-003 duplicate ID; L-016 invalid status; L-043 scope, Tracker key, https, refs |
| Names | L-054 `title` and `aliases` required (warning on an immutable snapshot); L-055 placeholder title, including a reserved feature with no Title in the registry; L-046 a title over 100 characters (a warning only; any wording is fine) |
| Citations and amendments | L-057 a citation names a missing, blank or changed line (weak or superseded source is a warning); L-062 a feature has a proposed amendment (review gate); L-083 an open business question (stage `spec`, blocking or not) names a feature (review gate; a `stage: dev` question may wait for sw-forge) |
| Shape | L-063 the INVEST table of an idea brief is malformed or hides a fail or unknown without a Reason |
| Illustration | L-064 a feature needs an illustration and has no picture and no dismissal (warning, review gate; not raised for the `agents` audience); L-070 a picture of the feature is not embedded in its feature, or an embedded image is missing (warning, review gate); L-065 a diagram cites a withdrawn or missing ID (warning, review gate) |
| Visual references | L-066 an `assets:` ID is unregistered or not cited in Context or UI/UX (error, review gate); L-067 a mockup, link or image registered for the feature is missing from `assets:` (warning, review gate) |
| Legacy names | L-056 a legacy ID (manifest `legacy_id_pattern`) in a body is not an alias of any artifact |
| Records and folders | L-058 unknown top-level folder (warning); L-059 a question without `affects`; L-060 a decision without decider and evidence; L-061 decider not in the manifest approvers (both warnings) |
| Graph and plan | L-047 stale `.feature`; L-048 task trace; L-049 graph stale or missing; L-050 a dependency breaks the work order (later group, missing feature, cycle; across projects: an unknown project, a feature with no feature, a cycle through any project); L-051 a task covered by two plans, or a plan covering a task the feature lacks; L-052 plan `Files:` path; L-053 absolute registry path |
| Acceptance criteria | L-006 at least two active criteria (the DoR's count); L-005 BO reference; L-007 Given/When/Then order; L-008 observable literal; L-014 `[NEEDS CLARIFICATION: Q-NNN]` markers, and any other unknown spelling in a feature (`unanswered (Q-NNN)`, `UNKNOWN —`); L-017 numbered AC heading |
| Business rules and NFRs | L-010 metric, threshold, condition; L-011 a worked example, or a criterion that names the rule; L-012 UI/UX names default, empty, loading and error, or the section starts with None (the DoR's test); L-013 exclusions with reason |
| Wording and leakage | L-009 vague word, ambiguous pronoun, unqualified "secure" (warning); L-015 implementation choice (warning); L-024 a diagram box with a border on one side only |
| Repeats | L-088 one rule ID worded two ways in two features; L-089 a Decisions or Check row that only says where the answer is; L-090 fourteen or more words in a row that stand in two sections, or in the feature and its plan (all warnings, review gate; `agent-style.md`, Before you write a line) |
| Publish contract | L-018 open questions resolved; L-037; L-045 (met by a fresh accept) |
| Snapshot and drift | L-040 card metadata, sections and size (Summary at most 150 words, file at most 80 lines); L-038 snapshot sections; L-039 contract checks; L-041 (warning)/L-042 published draft changed without a CR; L-044 Jira status mapping (warning) |
| Compiled content | L-071 source coverage; L-072 safe resolving relative links; L-074 no template filler; L-075 Then must differ from Given; L-077 front matter/body consistency and no stored derived Jira fields; L-078 reasoned None with searched source span for compiled features |
| Catalogue and delivery | L-080 actor/screen bundling and oversized-criteria warning; L-082 development readiness requires a complete plan (Context, Feature DoD, Verify with each check's command or `None — why` and a coverage floor, a Contract when another feature `needs_contract` it, a Files/Change/Tests section per planned task, real files, dependencies for shared files); L-085 a built (`done`) feature edited in place: a change to it is a nested CR inside it (`record.py change`); L-086 an accepted nested change request (`work/<group>/FEAT-NNN/changes/CR-NNN/`) still holds: its Delta rows name real criteria, each delta criterion is complete, Must not change lists criteria the Delta leaves alone, and its body is the one that was accepted; L-087 a doc's metadata `brief` says in two sentences at most what the doc does, in the writer's own words (not copied from the body), and is current with the body: a feature warns when it has none, a brief that breaks the shape is an error, a stale one warns (`recap.py brief`) |

Never weaken a rule, word list or threshold to pass a report. Record a waiver only where
the gate supports one.

These readings follow from the rules above, not from a relaxed word list:

- Exact limits are not vague: all, always, never, every, any and 100% are not on the L-009
  list (`agent-style.md` rule 11 keeps them). `at most 150 ms` is a limit and `support agent`
  a role, so L-009 does not fire; a bare `most` or `support` still does.
- A `Files:` path that a task is still ahead of is a file the plan will create. L-052 reports
  it as a warning while that task is `not-started` or `planned`, and as an error once it has
  started, because then the file is missing.
- A relative link inside an imported snapshot is evidence of what the source said. L-072
  reports it once per snapshot, never once per link.
- A `## Map` row may name a folder as well as a file: the mockups sit together under
  `screens/images/`, and the map is where a reader is told so. The folder row is valid when the
  folder exists and is never a "does not list" finding, because a folder is not a document.

## L-009 vague words

Matched exactly, case-insensitive, at word boundaries, in Goal, Acceptance criteria, Business
rules, Edge cases and error behavior, Non-functional and UI/UX, and in a whole BO, BR, FR or NFR
card. Quoted text and code spans are skipped. A hit means: replace with actor, threshold and condition, or drop the
hedge. The word is not forbidden elsewhere. List (mirrors `BANNED` in sw_lint.py):

fast, quick, slow, efficient, responsive, scalable, robust, reliable, flexible, modern,
seamless, user-friendly, intuitive, easy, simple, straightforward, clean, nice, some,
many, few, several, most, various, a lot, minimal, large, small, soon, asap, quickly,
real-time, near real-time, immediately, periodically, should, may, might, could,
ideally, preferably, where possible, if possible, as appropriate, as needed, where
applicable, etc., and so on, and/or, tbd, tbc, appropriate, adequate, reasonable,
sufficient, best practice, industry standard, state of the art, compliant, handle
errors gracefully, ensure, support, handle, manage, process, provide, allow, enable,
optimize, improve, enhance, minimize, maximize.

## L-015 implementation terms

Matched in Goal, Acceptance criteria, Business rules and BO/BR cards (mirrors `IMPL` in
sw_lint.py): sql, endpoint, microservice, kafka, redis, react, database table, json,
http 500.

Fix: move the choice to design notes and restate the rule as actor + observable outcome.
Requirements say what the actor needs; design owns how.
