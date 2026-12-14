# Resolve gaps without guessing

Read relevant artifacts before asking. Cite what you checked. Ask only about a real
gap, conflict or preference that the artifacts cannot settle. The current user message
and a filename glance count as checked context. A question whose only answer is free
text is not allowed: give options grounded in that context. If the user already
described the change, do not ask them to type it again. Record answers in
question and decision records so the next session does not ask again.

Question limits (the one rule; other files point here): at most five at once; in Discover one
or two per turn; at routing at most two. Rank by blocking impact, then uncertainty, then rework
cost.
Keep at most three clarification markers per document; move the rest into question records.
In a parallel batch the lead merges the workers' questions and asks five at a time. Use this shape:

> Q1 [blocking] Which refund window applies? Checked SRC-0001 and SRC-0002.
> A) 14 days -> the policy source needs amendment.
> B) 30 days -> the refund tiers need revision.
> Default if unanswered: leave Q-001 open; publication stays blocked.

Never apply a suggested answer without the user's choice. Save an unanswered question as
open. If any work depends on its answer, keep it blocking for those items and continue only
independent work. A non-blocking question (`--non-blocking`) changes no requirement while open.
Before review it closes too: answered, or closed as a labelled assumption
(`record.py q answer Q-NNN --answer "Assumed <value>"`), decided by the owner, or by the agent
and shown as `agent`. A blocking question needs the owner. Never create `status: assumed`. Finishing a station alone is
not a reason to ask (`handoff.md`), but a decision is due at any state. The command:

```sh
record.py q new --title <text> --owner <role> --affects <FEAT-NNN> \
  --status open --option "<choice and consequence>" --option "leave unresolved"
```

`record.py` lives in `_shared/scripts` of the skills that save questions. Run it from the project
folder or add `--cwd <project>`; add `--scope <SCOPE>` in a program. Never invent approval or choose a project
scope for an external write just to keep moving.

## Which stage a question belongs to, and when it must close

- `--stage spec` (the default) is a business question. Every one, blocking or not, is answered
  before review: `submit-review` refuses while one is open and lint rule L-083 reports it.
- `--stage dev` is a question only a developer can settle (a queue name, a file, a library). It
  needs `--why` and may wait for sw-forge, where it is listed under the plan's "Open Dev
  questions". It holds only the Dev plan of the feature it names: `forge.py plan` refuses a
  task while a blocking question names it or its feature, so it is answered while planning.
  It never holds a feature, an accept, tasks, a sibling feature or another group. Move a question between stages with
  `record.py q stage Q-001 --to dev --reason "<why>"`.
- A DEC still pending (`chain.py status` lists it as *to take in*) holds the same way: the
  Dev plans of the features it affects wait for it, nothing else. Business questions still
  hold the feature they name, as above.
- A question raised after review is a Dev question unless it changes the feature's meaning; if it
  does, change the feature through `record.py change` (`chain.md`, Changes) instead; a
  lifecycle step back never edits content.

## Writing the answer back

`record.py q answer` refuses to answer until it knows what the answer does to each feature the
question names. Give one of these per feature:

```sh
record.py q answer Q-001 --answer "<choice>" <decider and evidence flags> \
  --amend "FEAT-001||current wording||proposed wording"   # the feature's wording changes
record.py q answer Q-001 --answer "<choice>" <decider and evidence flags> \
  --no-change FEAT-001                                    # nothing in the feature changes
```

The decision records the outcome per feature (`reflected: {FEAT-001: AMD-003}` or `none`). In the
same step the question leaves the `Open questions` section of a draft feature; a plan records it under
"Open Dev questions". A feature in review keeps its text until the amendment (AMD) is applied:
edit the draft, then `record.py amend apply AMD-NNN`. An accepted feature or later changes
through `record.py change` (`chain.md`, Changes: in place while untouched, a nested CR under the
same feature once touched; then the answer opens that CR itself). Either way it needs a fresh accept.
A dev-stage answer never edits the feature. Withdrawing a question removes it from the same places.

Offer "show evidence", "correct this", "change scope" and "leave unresolved" throughout the
workflow. Reuse an explicit answer only while its scope and evidence remain current; changed
sources or contradictory instructions require another confirmation. Recommendations may be
marked recommended, never preselected as authorization. Before an item has an ID, use ASK-n
in the provisional analysis; transfer it to a Q with the shared script once an item exists.
