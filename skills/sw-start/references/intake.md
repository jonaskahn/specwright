# Intake, read-back and suggested replies

## First run (no workspace)
`start.py` returns `surface` and `intake`. Read the surface before asking. The current user
message is the change when it names the work; do not ask them to type it again. Ask at most
the questions the message and the surface left open, in one message, with options and a
default. Defaults are recommendations only.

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
2a. How heavy (`--depth`): light for a small tool, pilot or MVP (discover, clear stories, the
   owner's accept); full for a product, money, regulation or many teams (adds the three-reviewer
   debate). The foundation is offered at any depth. Recommend light unless the message points
   to full.
2b. How the work is broken down (`--layout`, always ask; `_shared/references/layout.md`):
   compact for a small project (feature → plan; a feature carries its own tasks and is accepted
   whole), layered for several outcomes, many features or teams, or required sign-off (epic →
   story → tasks → plan, each layer confirmed). Recommend compact unless the message points to
   layered. Say that it can be switched later by script, with nothing lost.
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
