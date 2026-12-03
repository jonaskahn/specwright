# Intake, read-back and suggested replies

## First run (no workspace)
`start.py` returns `surface` and `intake`. Read the surface before asking. The current user
message is the change when it names the work; do not ask them to type it again. Ask at most
the questions the message and the surface left open, in one message, with options and a
default. Defaults are recommendations only.

0. Work layout first, alone, as its own message (`--layout`, always asked;
   `_shared/references/layout.md`). It is a suggestion you discuss, not a form field:
   a. Analyse the idea first. From the user's words read: how many separate outcomes, about
      how many features, how many teams build from the spec, required sign-off or not. If the
      message does not say enough to size the work, ask that one thing first; never guess.
   b. `scripts/workspace.py layout suggest --outcomes N --features N --teams N [--signoff
      required]` returns the suggestion, its reasons and what would change it. It needs no
      workspace.
   c. Show both layouts as options. Mark one `(suggested)`. Under it write the why in one or
      two lines made from what the user said ("one outcome, about four features, you alone"),
      and one line on what would make you suggest the other. Example:

          How should we break this work down?
          A) compact (suggested): feature → plan. Why: one outcome (pre-order coffee), about
             four features, one developer. Each feature carries its own tasks; one accept each.
          B) layered: epic → story → tasks → plan. I would suggest this with a second
             outcome, more than a dozen features, a second team or required sign-off.
          You can switch later by script; nothing is lost.

   d. The user may pick either, or ask why. An unanswered question leaves it unresolved.
   The structure of a source never decides the layout: a Jira export with epics, a document
   with chapters or a code folder tree is material to cite, not the shape of the spec.
0a. Everything after the answer follows the chosen layout (`intake[0].then` and each
   question's `by_layout` in `start.py`):
   - compact: talk in features. Never ask the user to name, group under or confirm an epic.
     "How far" reads: features written (story and tasks) / accepted features / plan and
     prompts. Discover covers one purpose; Shape proposes the fewest features that each ship
     and stand alone.
   - layered: talk in outcomes first. Each outcome becomes an epic, then its features. "How
     far" reads: stories written / accepted stories / plan, tasks and prompts. Shape groups
     features under epics and the owner confirms each epic before any story is written.
   Read-back, questions at a stop and suggested replies use the same words.
1. Starting point: only when the message does not already name the change. An empty surface
   (no code, no docs, no README) offers the conversation, documents to import, or a register.
   It does not offer discover-docs or an existing system. A surface with files names them
   (README, `docs/`, a code marker) and may offer a scan. `context_intake` uses the same
   glance. No document-body scan without consent.
1b. Material (always ask, even when the message names the idea): "What material do you have
   for this?" with several picks allowed: mockups or designs, documents, tickets or a backlog,
   an app or code that already runs, links, or nothing yet. For each pick, ask the user to
   attach the files or give the path or link, in the same message. "Nothing yet" is a fine
   answer; never push. Everything collected is imported as a source in sw-craft Intake before
   Discover starts, and is treated as material, not as the structure of the analysis.
2. How far: spec / review / plan → pass as `--until spec|review|plan` to every `finish.py` call
   of this run. Skip when the message already says how far. Recommend review for BA delivery.
   Select plan only on the user’s explicit Dev request; it adds implementation plans and
   prompts after acceptance, never automatic permission.
2a. How heavy (`--depth`): light = discover, clear stories, the owner's accept; full = adds
   independent reviewers before the accept, picked for each feature from what it is about
   (`../sw-craft/references/debate.md`). Recommend from the idea, never from a list of project
   kinds: full when a wrong story would be costly here, and name the reason in the user's own
   terms (other people's money, a legal or contract duty, personal data, safety, data that
   cannot be restored, several teams building from one story); otherwise light. A small tool
   can need full and a large product's small change can be light. The foundation is offered
   at any depth.
2b. Where the spec history lives (`--repo`): with the code (`shared`, the default: committed
   and pushed with the repository, so a team sees it) or local only (`local`: its own git
   inside `.specwright/`, hidden from the code repository, nothing pushed). Recommend shared
   unless the user says the spec must not go to the remote with the code. Publishing to a
   tracker works in both. Switchable later (`workspace.py repo set`).
2c. Session size (`--session`): how much one coding-agent prompt may carry (small ≈ 4 files,
   medium ≈ 8, large ≈ 15). Recommend medium. Skip when the user stops at review.
2d. Name and scope: propose both from the message ("Coffee pre-order", `CPO`); the user may
   correct them. `workspace.py init` needs `--name`, `--scope` and `--mode` (use `flat` for one
   project; `program` only when the user names several). "How far" is not an init flag: pass it
   as `--until` to each `finish.py` call. Skip the "starting point" question when the message
   already names the idea.
3. Stack: detected layers → lock as detected / edit first / no lock. No code → name it now /
   decide at plan time / no lock. Skip when the message already chose.

With an ask-user tool, use tappable options and consequences. Never a free-text-only question.
Unanswered → leave unresolved; do not initialize using guessed answers or run the scan.
Continue only independent work, including shaping a change the user already described.

## Read-back
Before a run that writes more than one file, print one line:
`I will: shape the refund idea → spec ~3 features (compact: story and tasks together) → stop at review for your accept.`
This restates explicit choices, never invents missing ones. The user may correct it at any state.

## Questions at a stop
- Lead with the blocking ones. Each: options, consequence per option, default.
- End with 2–3 ready replies the user can send as-is, e.g.
  `yes, all` · `accept FEAT-001 only` · `Q1: B`.

## "help" / "what can you do"
Print `start.py --brief`. Then one line: the next step from `handoff.say`.
