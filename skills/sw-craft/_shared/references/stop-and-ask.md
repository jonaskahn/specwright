# Resolve gaps without guessing

Read relevant artifacts before asking, and cite what you checked. Ask only about a real gap,
conflict or preference the artifacts cannot settle. The current user message and a filename
glance count as checked context. Never ask a question whose only answer is free text: give
options grounded in that context. If the user already described the change, do not ask them to
type it again. Write every answer down so the next session does not ask again.

Where an answer goes:

- **Answered in the conversation** (the usual case while writing a brief or a draft feature):
  one row in that document's `## Decisions` table, `| Question | Answer | Decided by | Date |`,
  and the document's text changed to match. No question or decision file. In a feature the row
  is written only when no rule or criterion shows the answer already.
- **A choice you made yourself** (the owner did not state it and it did not stop the work): one
  bullet under the feature's `## Check before you accept`, in plain words with what it changes.
  The owner's accept of the feature accepts it. Never list it in Decisions as well.
- **A question record** (`record.py q new`) only when the answer has to wait or travel: the
  owner is not here, the question stays open (blocking or not), it is a Dev question
  (`--stage dev`), it quotes a source conflict, or it is raised once the feature is in review
  or later. Its answer (`record.py q answer`) writes the decision record, as below.

Question limits (the one rule; other files point here): at most five at once; in Discover one
or two per turn; at routing an existing workspace at most two (sw-start's first-run intake uses
the general five). Rank by blocking impact, then uncertainty, then rework
cost.
Keep at most three clarification markers (`[NEEDS CLARIFICATION: Q-NNN]`) per document, only in
a draft, only for a non-blocking unknown found while writing, each linked to a real Q; move the
rest into question records. Review accepts none (sw-craft `clarity-gate.md`).
In a parallel batch the lead merges the workers' questions and asks five at a time. Use this shape:

> Q1 [blocking] Which refund window applies? Checked SRC-0001 and SRC-0002.
> A) 14 days -> the policy source needs amendment.
> B) 30 days -> the refund tiers need revision.
> Default if unanswered: leave Q-001 open; FEAT-001 stays in spec.

Never apply a suggested answer without the user's choice. Save an unanswered question as
open. If any work depends on its answer, keep it blocking for those items; continue only
independent work. A non-blocking question (`--non-blocking`) changes no requirement while open.
It also closes before review: answered, or closed as a labelled assumption
(`record.py q answer Q-NNN --answer "Assumed <value>"`), decided by the owner, or by the agent
where the station skills' `governance.md` (Who confirmed) allows it. A blocking question needs the owner. Never create `status: assumed`.
Finishing a station alone is not a reason to ask (station skills: `handoff.md`), but a decision is due at any
state. The command:

```sh
record.py q new --title <text> --owner <role> --affects <FEAT-NNN> \
  --status open --option "<choice and consequence>" --option "leave unresolved"
```

`record.py` lives in `_shared/scripts` of the skills that save questions. Run it from the
project folder or add `--cwd <project>`. In a program, add `--scope <SCOPE>`. Never invent
approval or choose a project scope for an external write to keep moving.

## Which stage a question belongs to, and when it must close

- `--stage spec` (the default) is a business question. Every one, blocking or not, is answered
  before review: `submit-review` refuses while one is open and lint rule L-083 reports it.
- `--stage dev` is a question only a developer can settle (a queue name, a file, a library). It
  needs `--why` and may wait for sw-forge, which lists it under the plan's "Open Dev
  questions". It holds only the Dev plan of the feature it names: `forge.py plan` refuses a
  task while a blocking question names it or its feature, so it is answered while planning.
  It never holds a feature, an accept, tasks, a sibling feature or another group. Move a
  question between stages with `record.py q stage Q-001 --to dev --reason "<why>"`.
- A DEC still pending (`chain.py status` lists it as *to take in*) holds the same way: the
  Dev plans of the features it affects wait for it, nothing else. Business questions still
  hold the feature they name, as above.
- A question raised after review is a Dev question unless it changes the feature's meaning. If
  it does, change the feature through `record.py change` (station skills: `chain.md`, Changes) instead. A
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

The decision records the outcome per feature (`reflected: {FEAT-001: AMD-003}` or `none`). In
the same step the question leaves the `Open questions` section of a draft feature; a plan
records it under "Open Dev questions". A draft or a feature in review is edited directly, and its amendment
(AMD) is applied with `record.py amend apply AMD-NNN` (station skills: `chain.md`, Changes). An
accepted feature or later changes through `record.py change` (station skills: `chain.md`, Changes: in place while untouched, a
nested CR under the same feature once touched; then the answer opens that CR itself). Either
way it needs a fresh accept. A dev-stage answer never edits the feature. Withdrawing a question
removes it from the same places.

Offer "show evidence", "correct this", "change scope" and "leave unresolved" throughout the
workflow. Reuse an explicit answer only while its scope and evidence stay current. Changed
sources or contradictory instructions need another confirmation. A recommendation may be
marked recommended, never preselected as authorization. Before an item has an ID, use ASK-n in
the provisional analysis. Once the item exists, move it to a Q with the shared script.
