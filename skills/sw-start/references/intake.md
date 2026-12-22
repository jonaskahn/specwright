# Intake, read-back and suggested replies

## First run (no workspace)
`start.py` returns `surface` and `intake`. Read the surface before asking. When the current
user message names the work, it is the change; do not ask them to type it again. Ask only the
questions the message and the surface left open, in the order `intake` lists them (the most
needed first; the rest in the next message; limits: `_shared/references/stop-and-ask.md`), with
options and a default. Defaults are recommendations only. `intake_defaults` (2b', 2c) are not asked: the
read-back states them and the user may change them there.

0. No question about how the work is broken down: there is one model. Features are worked in
   groups; each feature carries its own tasks, written with it. Each feature is
   planned once its own tasks are confirmed (`_shared/references/chain.md`). Talk in features
   and groups. sw-craft Shape names a group when it proposes the first split; never ask for one
   before the idea is understood.
   A source's structure never decides the groups: a Jira export, a document with chapters or a
   code folder tree is material to cite, not the shape of the spec.
   "How far" reads: features written / accepted features / plan and prompts.
   An empty surface (no code, no docs, no README) offers the conversation, documents to import,
   or a register. It does not offer discover-docs or an existing system. A surface with files
   names them (README, `docs/`, a code marker) and may offer a scan. `context_intake` uses the
   same glance. No document-body scan without consent.
1b. Material (always ask, even when the message names the idea): "What material do you have
   for this?" with several picks allowed: mockups or designs, documents, tickets or a backlog,
   an app or code that already runs, links, or nothing yet. For each pick, ask the user to
   attach the files or give the path or link, in the same message. "Nothing yet" is a fine
   answer; never push. sw-craft Intake imports everything collected before Discover starts, as
   material, not as the structure of the analysis. More than a few files (a folder, an export,
   a drive): say they are imported in batches under a token budget (default 40,000 tokens; the
   owner may change it) and that the owner is asked only when a new kind of document appears
   (`../sw-craft/references/intake-batches.md`).
2. How far: spec / review / plan → pass as `--until spec|review|plan` to every `finish.py` call
   of this run. Skip when the message already says how far. Recommend review for BA delivery.
   Select plan only on the user’s explicit Dev request. Even then the run stops at the Dev menu
   after the accept; picking plan there is the Dev request (`_shared/references/handoff.md`,
   The role boundary).
2a. How heavy (`--depth`): light = a shorter Discover, Value may stay Unknown; full = every
   Discover area, Value blocking. Either depth: one critic per feature, lenses and personas
   only for a real risk (`../sw-craft/references/debate.md`). Recommend from the idea, never from a list of project
   kinds: full when a wrong feature would be costly here, naming the reason in the user's own
   terms (other people's money, a legal or contract duty, personal data, safety, data that
   cannot be restored, several teams building from one feature); otherwise light. A small tool
   can need full; a large product's small change can be light. The foundation is offered at
   any depth.
2b. Where the spec history lives (`--repo`): with the code (`shared`, the default: committed
   and pushed with the repository, so a team sees it) or local only (`local`: its own git
   inside `.specwright/`, hidden from the code repository, nothing pushed). Recommend shared
   unless the user says the spec must not go to the remote with the code. Publishing to a
   tracker works in both. Switchable later (`workspace.py repo set`).
2b'. Audience (`--audience`, read-back default): who the spec is presented for. `fusion` (the default) presents it
   for the owner, the team and the coding agent; `agents` keeps every gate and the whole
   Discover conversation, and presents less for people (`_shared/references/audience.md`).
   Default agents only when the user says coding agents build it and no one else reads the
   spec; otherwise fusion. Switchable later (`workspace.py governance set audience`).
2c. Session size (`--session`, read-back default): how much one coding-agent prompt may carry
   (small ≈ 4 files, medium ≈ 8, large ≈ 15). Default medium.
2d. Name and scope: propose both from the message ("Coffee pre-order", `CPO`); the user may
   correct them. `workspace.py init` needs `--name`, `--scope` and `--mode` (`flat` for one
   project; `program` only when the user names several, or picks one project per app in 2e).
2e. Projects, only when `surface.apps` lists two or more app folders (`platform/mobile`,
   `platform/frontend` ...): one project for all, each app a code root (the default), or one
   project per app with the suggested codes, which the user may change. Per app: `init --mode
   program --scope <CODE> --name <Name> --code <folder>` once per app, from the parent folder.
   Recommend from how the apps are owned, never from their number
   (`_shared/references/projects.md`). "How far" is not an init flag: pass it as `--until` to
   each `finish.py` call. Skip the "starting point" question when the message already names
   the idea.
3. Stack: detected layers → lock as detected / edit first / no lock. No code → name it now /
   decide at plan time / no lock. Skip when the message already chose.

With an ask-user tool, use tappable options and consequences. Never a free-text-only question.
Unanswered → leave unresolved; do not initialize from guessed answers or run the scan.
Continue only independent work, including shaping a change the user already described.

## Read-back
Before a run that writes more than one file, print one line:
`I will: shape the refund idea → group `refunds`, ~3 features with their tasks → stop at review for your accept (audience fusion, session medium; say to change).`
It restates explicit choices and the `intake_defaults`, and never invents missing ones. The user may correct it at any
state.

## Questions at a stop
- Lead with the blocking ones. Each: options, consequence per option, default.
- End with 2–3 ready replies the user can send as-is, e.g.
`I will: shape the refund idea → group `refunds`, ~3 features with their tasks → stop at review for your accept.`

## "help" / "what can you do"
Print `start.py --brief`. Then one line: the next step from `handoff.say`.
