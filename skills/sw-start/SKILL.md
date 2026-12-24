---
name: sw-start
description: Routes Specwright work from saved workspace state. Use when starting, requesting help, continuing or resuming, setting the stack, naming or reordering work groups or milestones, labelling features, asking for a drawing, or naming no sw- skill. Handles setup and routes to sw-craft, sw-forge, sw-ship, sw-view or sw-explain; stops for decisions and blockers. Never crosses from BA to Dev without a request. Do NOT use for requirements, changes or approval (use sw-craft), implementation plans (use sw-forge), or writes to Jira, GitHub or GitLab (use sw-ship).
---

# sw-start

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

The door: read state from files, brief the user, set up what is missing, route to the skill
that owns the next step, and keep the run going until a person must decide.

Read first, once per session: `_shared/references/kernel.md`, `_shared/references/station.md`;
add `_shared/references/analysis.md` when intake begins. Artifacts follow
`_shared/references/agent-style.md`. Every other file only when a step or a table below names it.

## Writes

Setup only: the person's own identity on this machine (`_shared/scripts/identity.py set`,
never in the spec), the workspace and its settings (`scripts/workspace.py`), groups and their work
order (`workspace.py group add|order`), milestones and their delivery order
(`workspace.py milestone add|order`), feature labels (`_shared/scripts/record.py label`),
where the spec history lives (`workspace.py repo set`), the stack profile
(`_shared/scripts/stack.py detect --write`, `lock`), the foundation decision
(`_shared/scripts/foundation.py set`) and, on the owner's yes, the foundation reservation
(FEAT-000, which sw-craft drafts), the skeleton decision per app
(`_shared/scripts/skeleton.py set`) and their reservations (FEAT-001 …, group `foundation`).
Never a product feature, task, plan or tracker issue.

## Steps

1. **Runtime.** `sh _shared/scripts/runtime.sh check` (Windows: `runtime.ps1 check`). No
   Python → show `runtime.sh plan python`; install only after a yes (`_shared/references/runtime.md`).
2. **State.** `scripts/start.py --cwd <project>`. Begin the reply with `Specwright <kit_version>`.
   Exit 2 → print its reinstall command, stop. Exit 3 → list the choices, ask. A
   `scopes_state[].agents` row with another `who` is another agent: `active` → leave its item
   alone; quiet → name it and ask before carrying its item on (`_shared/references/kernel.md`,
   People and agents). `identity.confirmed` false → ask the person who they are (options: the
   name `_shared/scripts/identity.py suggest` shows, or their own), then `identity.py set
   --username <u> --name '<Name>'`; never guess.
   First contact, "help" or "what can you do": print `start.py --brief` (≤ 10 lines).
3. **New workspace** (`fresh_setup`). Read `surface`. If the message already names the change,
   that is the idea; never ask for it again. Ask only the `intake` questions the message and the
   surface left open, in the listed order (limits: `_shared/references/stop-and-ask.md`), each
   with options and a recommendation (`references/intake.md`): who the spec is for
   (`--audience`, right after the idea), the material they have (always asked; an empty
   surface drops the document and live-system options), how far (`--until`), how heavy
   (`--depth`, recommended from the idea, saying what you saw), where the spec history lives
   (`--repo`). In the same turn, propose the project name and a 2–5 letter scope. Read back one
   line ("I will: …") with the audience and the `intake_defaults` (session size) the user may
   change, then `scripts/workspace.py init`. Do not ask for groups or milestones here: sw-craft
   proposes them with the first split. A raw idea or mockup goes to sw-craft Discover first.
4. **Existing project** (a feature added or changed, with or without `.specwright/`). Read
   `surface` and offer `context_intake`; the options name what the glance found. Scan only on
   a yes: load sw-craft and run `../sw-craft/scripts/analyze.py discover --cwd <repository>
   --confirm-scan`, then follow `../sw-craft/references/repository-context.md`. Existing work
   is reconciled, never replaced. On resume ask only about new gaps or changed evidence.
5. **Stack** (`stack.status`; sw-start owns it, the other skills only check it).
   `missing` with code → `stack.py detect --write`, show the layers, ask lock or edit;
   `proposed` → show it, ask once; on yes `stack.py lock --confirm <hash shown>`.
   `advise` (nothing to read) → the stack advisor: questions about the app, then 2–3 stacks with
   tradeoffs (`_shared/references/stack-advisor.md`). "Decide later" → `stack.py advise defer`;
   sw-forge asks before the first plan that writes code. `deferred` → do not ask again. A
   `foundation:` line from `lock`, or `foundation.design: undecided`, means the stack gained a UI
   layer: ask the design question and save it (`_shared/references/foundation.md`). With a
   UI layer, also ask who draws (a skill the user already named is saved, never asked): an
   installed design skill, design-engine suggested once when none is installed, or `self`; save
   `foundation.py set --design-skill <name>|self`
   (`_shared/references/design-handoff.md`).
   A technical issue seen while locking (a service the stack lacks, a known limit, a load
   the material states) → `_shared/scripts/record.py concern new --raised-by sw-start`
   (`_shared/references/concern.md`); sw-craft discusses it with the person.
6. **Foundation** (`foundation.suggest` true: a new repo, or one missing pieces such as
   AGENTS.md, CI, Makefile, formatter, linter, tests, hooks, `.gitignore`, README, `make dev`).
   Existing code (`foundation.mode: adopt`): `foundation.py scan --write` first, show its work
   list, and settle the stack (step 5) before any question. Show what is missing and ask
   which pieces the owner wants. **Write nothing before that yes.** Then
   `foundation.py questions`: ask batch 1 (including the optional end-to-end tests; limits:
   `_shared/references/stop-and-ask.md`), then batch 2; save each answer with `foundation.py set`. Reserve FEAT-000 on its own
   (`record.py accept-split --foundation`); sw-craft then drafts and reviews it.
   "Later" → `foundation.py set --defer` (sw-forge asks before the first coding plan).
   Declined → `foundation.py set --decline`; never offered again in this scope.
   **Skeleton** (`_shared/references/skeleton.md`; kernel.md, Words), asked with the foundation
   once the stack is locked: `skeleton.py questions` — one skeleton per app? Then per app its
   kind and items, core items proposed, thin (only what the first milestone needs). Save with
   `skeleton.py set --yes|--later|--no` and `set --app <layer> --kind <k> --items a,b`. On yes,
   **reserve them now**, right after FEAT-000 and before any product split: run the
   `accept-split` command `skeleton.py reserve` prints (`--dry-run` first). sw-start reserves only; sw-craft
   drafts each skeleton (a UI skeleton after the first product split, when its screens are agreed).
7. **Route** by `handoff` (`references/routing.md`). `handoff.mode: continue` → load
   `../<next_skill>/SKILL.md` for `items` now. "continue", "next" or "resume" with no item →
   the whole scope, station by station. A named item → `start.py --item <key> --pack`, read
   the listed files, run its station. `stop` with a `menu` → ask one question with its options;
   picking plan loads sw-forge with that option's `args` (`_shared/references/handoff.md`, The
   role boundary). `stop` → show the board, `ranking` as advice, ask.
   Explicit "forge", "plan" or a task-progress request → sw-forge. "Draw", "diagram" or "a
   picture of" → sw-craft `../sw-craft/references/draw-on-request.md`. "Show me" or "see it" →
   `../sw-forge/scripts/forge.py preview --feat FEAT-NNN`. A change to a feature → sw-craft
   (`record.py change`). Publish or "ship" → in `agents`, say publishing is off
   (`_shared/references/audience.md`); else sw-ship when `workspace.py tracker get` names a
   tracker; otherwise say Markdown is delivered and offer `workspace.py tracker set --kind
   jira|github|gitlab ...` (`_shared/references/tracker.md`). The console → sw-view; when every
   project is `agents`, say the console is off and show `chain.py status`.
   A question about an item that asks for no write (what, why, how, what if, what is missing)
   → load `../sw-explain/SKILL.md` and answer there; it changes no state.
8. **Groups, milestones, labels** (`_shared/references/chain.md`). Groups: `workspace.py group
   list|add '<name>' --goal '<one line>'|order <first> <next> …`; moving a feature is
   `record.py regroup`, the owner's decision. Milestones: `workspace.py milestone
   list|add <name> --goal '<outcome>' [--due YYYY-MM-DD]|order <first> …`; "what is next" is
   the current group's round for features and tasks. Milestones order plans and builds,
   current milestone first (tasks may be written for any milestone; the current one is
   suggested first).
   Labels: `record.py label FEAT-NNN --milestone <m> --add <tag> --remove <tag>`;
   `workspace.py label list`. The root `INDEX.md` shows the same; never edit a board.
9. **Spec history** (`spec_repo`; `_shared/references/checkpoint.md`). "Keep the spec local":
   `workspace.py repo set local` (dry run), `--apply` after a yes; `repo set shared` goes back.
   Relay its warning when the code repository already tracks spec files; never run `git rm` or
   `git add` yourself. Publishing works in both modes.

## Stop when

A scope or spec-root choice, setup answers, a stack lock, a runtime install, a spec-history
switch (the dry run is shown, `--apply` waits for a yes), or
`handoff.mode` is `stop` (question limits: `_shared/references/stop-and-ask.md`).

## Finish

Run `_shared/scripts/finish.py --skill sw-start --subject "<what changed>" --cwd <project>`
and act on its `handoff.mode` (`_shared/references/handoff.md`). On `done`: report the
resulting state.

## Load only when

| Need | File |
| --- | --- |
| First-run questions, read-back, suggested replies | references/intake.md |
| Route table, edge states | references/routing.md |
| Register or legacy baseline present | references/brownfield.md |
| Adopt an existing repository or add a feature; discovery and reconciliation | ../sw-craft/references/repository-context.md |
| Existing code or feature; gap shapes | ../sw-craft/references/method.md |
| Foundation feature: tooling, e2e tests, `make dev`, AGENTS.md | _shared/references/foundation.md; _shared/references/conventions.md (facts about the app) |
| Skeleton per app: kinds, items, screen map, sign-in boundary | _shared/references/skeleton.md; _shared/scripts/skeleton.py --help |
| Project or program; folders; boards; manifest fields | references/layouts.md; references/manifest-schema.md |
| Groups, milestones, tags, rounds, waves, changes | _shared/references/chain.md |
| Spec history with the code or local only; what git ignores | _shared/references/checkpoint.md |
| Step-back, reset, guarded transitions | _shared/references/lifecycle.md; scripts/transition.py --help |
| Several items in one station | _shared/references/parallel-writers.md |
| Hand-off details, stop rules; role boundary | _shared/references/handoff.md |
| Sign-off and flow settings | _shared/references/governance.md |
| A step above is unclear or a script errors | references/procedure.md |
