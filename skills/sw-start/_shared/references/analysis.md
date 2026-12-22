# Analysis rules

sw-craft reads these once per session; sw-start reads them when intake begins (after
`kernel.md` and `station.md`). They govern what is understood, decided and written down before
anything is split, accepted or tasked.

## Analysis first
- Understand before you write: purpose, people, today's workaround, pain, value, constraints,
  riskiest assumption (`sw-craft/references/discover.md`). A mockup is one possible solution.
- The spec's own structure is yours and the owner's: the groups, the split, the item
  folders. No source decides it. A backlog's epics are not the groups. A document's chapters, a
  mockup's screens or the code's folders are not the split.
- Sources are material, not the analysis. Documents, mockups, tickets, emails and code are
  evidence to cite. Analyse independently. Never copy a source's headings, order, screen list
  or ticket breakdown into groups or features. Never treat a proposed solution in a source as
  the requirement. Facts cite their source; the structure comes from your analysis.
- Nothing is relied on until the user has discussed and confirmed it: the Purpose card
  before the split, each feature before its accept. Drafts are written as you go and shown
  when they change shape.
- Features first, then feature by feature, always connected. Each feature is written with its
  tasks and accepted with them (features in parallel). Then each feature moves alone to plan
  and code, once accepted. Order inside a round comes from
  `depends_on` and `Depends on:`, never from who finished first. A decision at any stage flows
  back to every layer it reaches (`_shared/references/chain.md`,
  `_shared/scripts/chain.py status`). Each confirmation records
  `confirmed_by: human | agent | both`.
- A group is a folder under `work/` and a line in `project.yaml`; add or reorder groups and
  move features only with the scripts (`workspace.py group`, `record.py regroup`), never by
  hand.
- Never invent a number, user group, date or boundary to complete a section; an unknown takes
  its artifact's marker (`agent-style.md` rule 7).
- Nothing open reaches a task. Blocking questions close before the split. Every question and
  conflict closes before the feature is accepted (`sw-craft/references/clarity-gate.md`).

## What the user said
- The current user message is stated intent. A filename glance (names, code markers, doc
  directories, a README) is context, not a discovery scan. Do not ask the user to retype either.
  Still never guess identity, scope boundaries, business rules, thresholds, dependencies,
  completion, or approval. Defaults are recommendations, not answers. Leave unanswered decisions
  open; continue only independent work. Never assume an answer or accept on your own, even with
  high-confidence evidence; `agent` confirms only as `governance.md` (Who confirmed) allows.
- Before initial repository discovery, offer scan / selected files or items / describe first,
  using what the glance found. An empty folder gets no discover-docs offer. Scan document
  bodies only after the user's choice. Discovery is read-only and never imports or links by
  itself.
