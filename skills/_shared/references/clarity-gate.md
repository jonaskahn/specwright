# Clarity gate: discuss, confirm, then write

Nothing unclear is ever written down. An idea brief, an epic, a feature, a story, a task or a
coding prompt is written only after the user has discussed it with you and confirmed it. The
conversation is where things become clear; the files are the record of what was confirmed.

## How the conversation runs

- Talk first. Ask one or two questions per turn, each with options, what each changes and your
  recommended answer (`stop-and-ask.md`). Save each question with `record.py q new` and each
  answer with `record.py q answer`: these records are the memory of the discussion, so nothing
  is lost if the chat stops. They are the only thing written while discussing.
- Your recommendation becomes the answer only when the user says so ("yes", "use your pick").
  Silence, "not sure" or "whatever" is not an answer: explain what changes, offer a cheap way to
  find out, and ask again.
- When everything for the next artifact is answered, play it back in plain words in the chat
  (the Purpose card, the slices, the story's purpose and criteria) and ask: "Shall I write this
  down?" Write only after the yes, and write exactly what was confirmed: no `Unknown`, no
  placeholder, no `[NEEDS CLARIFICATION]` marker, no default the user never confirmed.
- Something new turns unclear while you write? Stop writing that part, ask, and continue once
  answered. Never fill the gap with a guess to finish the file.

## The gates

| Before writing | Must be true | Checked by |
| --- | --- | --- |
| The idea brief | every question on the idea answered; the user confirmed the play-back | `discover.py check` (no Unknown, no open question) |
| The epic and features (the split) | the owner agreed the brief (hash) and every question is answered | `record.py accept-split --idea` |
| A story | its purpose and criteria were played back and confirmed; no open question on it | lint L-014 (no markers at any gate) |
| Review | no unanswered question on the feature (open, proposed or assumed) | `submit-review` |
| The accept | the same | `review.py accept` |
| Tasks and prompts | an accepted story; a gap goes back to sw-spec as a question | sw-plan |

An assumed default (`--status assumed`) is a question, not an answer: it counts as unanswered at
every gate until the user confirms it.

## A story is clear when

- **One purpose**: one sentence naming the actor, the situation, the result and the pain from
  the idea brief it removes.
- **It ships alone**: it can be built, tested and shown to the owner without another story.
- **Every criterion is testable** and traces to a source, an answered question or a decision.
- **No conflict is left**: each disagreement between sources or people has a decision (DEC).

## Signs it is not clear yet

- You need a number, a role, a date or a rule nobody gave you.
- It copies a screen title ("Dashboard") or its outcome is a feature ("has filters").
- Two stories cannot be tested without each other.
- You are about to write "probably", "for now", "TBD" or a default the user never confirmed.
