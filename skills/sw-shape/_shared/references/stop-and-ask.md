# Resolve gaps without guessing

Read relevant artifacts before asking. Cite what you checked. Ask only about a real
gap, conflict or preference that the artifacts cannot settle. Record answers in
question and decision records so the next session does not ask again.

In a conversation (sw-discover, clarifying a story with the owner) ask one or two questions per
turn and let the next question follow from the answer. At a batch stop (routing, review, a
parallel run) ask at most five at once; routing may ask fewer (sw-start asks at most two at
routing time). Ask what changes scope, behaviour, data or money first, then the details.
Clarification markers follow L-014 (`rule-catalog.md`); move the rest into question records.
In a parallel batch the lead merges the workers' questions and asks five at a time. Use this shape:

> Q1 Which refund window applies? Checked SRC-0001 and SRC-0002.
> A) 14 days -> the policy source needs amendment.
> B) 30 days -> the refund tiers need revision.
> Recommended: A, because the newer policy page names 14 days.
> Default if unanswered: leave Q-001 open; publication stays blocked.

Every unknown is asked, not assumed (`clarity-gate.md`). Save the question, ask it in the same
reply, keep writing what is already clear, and fill the gap the moment the user answers. A
recommended default becomes the answer only when the user says so. Finishing a station is never a
reason to ask (`handoff.md`). The command:

```sh
record.py q new --title <text> --affects <FEAT-NNN | IDEA-slug> --option "A) ..." --option "B) ..."
record.py q answer Q-NNN --answer "<what the user said>"
```

`--status assumed --default <text>` still exists for a workshop that must keep moving, but an
assumed question counts as unanswered at every gate until the user confirms it.

`record.py` lives in `_shared/scripts` of the skills that save questions. Run it from the project
folder or add `--cwd <project>`; add `--scope <SCOPE>` in a program. Never invent approval or choose a project
scope for an external write just to keep moving.
