---
name: sw-start
description: Routes Specwright work from saved workspace state. Use when starting, requesting help, continuing or resuming, setting the stack, choosing or switching the work layout (epic → story → tasks → plan, or feature → plan), or naming no sw- skill. Handles setup and routes to sw-craft, sw-forge, sw-ship or sw-view; stops for decisions and blockers. Never crosses from BA to Dev without a request. Do NOT use for requirements or approval (use sw-craft), implementation plans (use sw-forge), or writes to Jira, GitHub or GitLab (use sw-ship).
---

# sw-start

Entry point. Read state from files, brief the user, set up, route, keep the run going.

Rules: `_shared/references/kernel.md` (read once per session). Artifacts follow
`_shared/references/agent-style.md`.

## Writes

Setup only: the workspace and its settings (`scripts/workspace.py`), the work layout and a
switch of it (`scripts/workspace.py layout set`, which moves files and edits no content), where
the spec history lives (`scripts/workspace.py repo set`), the
stack profile (`stack.py detect --write`, `lock`), the foundation decision (`foundation.py
set`) and, on the owner's yes, the foundation reservation and draft (EPIC-000 / FEAT-000;
FEAT-000 alone in the compact layout), which sw-craft takes over. Never a product story, task,
plan or tracker issue.

## Steps

0. `sh _shared/scripts/runtime.sh check` (Windows: `runtime.ps1 check`). No Python → follow the Runtimes step before any Python command.
1. `scripts/start.py --cwd <project>`. Begin the reply with `Specwright <kit_version>`.
   Exit 2 → print its reinstall command, stop. Exit 3 → list the choices, ask.
2. First contact, "help" or "what can you do": print `start.py --brief` (≤ 10 lines).
3. No workspace (`fresh_setup`): read `surface` first. If the user's message already names the
   change, that is the idea; do not ask them to retype it. Ask only the `intake` questions the
   message and the surface left open (options, recommendations, never automatic answers;
   `references/intake.md`): first, in its own message, how the work is broken down (`layout`:
   compact = feature → plan, layered = epic → story → tasks → plan). Analyse the idea, run
   `scripts/workspace.py layout suggest`, show both options with one marked `(suggested)` and
   the why in the user's own terms, before looking at any material and never from a source's
   structure. Word every later question, the read-back and the hand-off to sw-craft for the
   layout chosen (compact: features, no epic talk; layered: outcomes, then features). Then the
   material they have (always asked: mockups, documents, tickets, a running app, links, or
   nothing yet), how far, how heavy (`depth`; recommend from the idea, saying what you saw),
   where the spec history lives (`repo`: with the code, or local only), session size. Propose the project
   name and a 2–5 letter scope from the message and ask in the same turn. An empty surface drops
   discover-docs and existing-system options. Read back one line ("I will: …"), then
   `scripts/workspace.py init` with the shape and answers (`--depth`, `--layout`, `--repo`,
   `--session`).
   Map "how far" to `--until`. A raw idea or mockup goes to sw-craft Discover first, never straight to
   stories.
4. Adding or changing a feature in an existing project, with or without `.specwright/`:
   read `surface` and offer `context_intake`. An empty surface does not offer a document scan;
   use the user's words. Otherwise the options name what the glance found. Ask before scanning;
   no answer means no scan. On scan consent, load sw-craft and run
   `../sw-craft/scripts/analyze.py discover --cwd <repository> --confirm-scan` from sw-start.
   Follow `../sw-craft/references/repository-context.md` before drafting or linking anything.
   Existing work is reconciled, not replaced. On resume ask only about new gaps or changed evidence.
5. Stack (`stack.status`): `missing` with code → `_shared/scripts/stack.py detect --write`, show
   the layers, ask lock/edit; `proposed` → show and ask once; on yes run
   `stack.py lock --confirm <hash shown>`. `advise` (nothing to read, nothing decided) → offer the
   stack advisor: questions about the app, then 2–3 stacks with tradeoffs
   (`_shared/references/stack-advisor.md`). "Decide later" → `stack.py advise defer`; sw-forge
   asks before the first plan that writes code. `deferred` → do not ask again.
6. Foundation (any depth, whenever `foundation.suggest` is true: a new repo, or an existing one
   missing pieces such as AGENTS.md, CI, Makefile, formatter, linter, tests, git hooks,
   .gitignore or README; `_shared/references/foundation.md`). Show what is missing and ask the
   user which pieces they want. **Write nothing before that yes.** Then check current tool
   guidance, ask `_shared/scripts/foundation.py questions` in one message, save answers
   (`foundation.py set`), reserve EPIC-000 / FEAT-000 (`record.py accept-split --foundation`,
   on its own), draft it, continue in sw-craft. Declined → never offer again in this scope.
   "Later" or "not sure yet" → `foundation.py set --defer`; sw-forge asks before it plans the
   first feature that writes code. Do not ask the tooling questions now.
7. Route by `handoff` (`references/routing.md`): `continue` → load `../<next_skill>/SKILL.md` for
   `items` now; "continue", "next", "resume" with no item → whole scope, station by station;
   a named item → `start.py --item <key> --pack`, read the listed files, run its station.
   `stop` with a `menu` → ask one question with its options (plan with forge, view board, publish,
   stop here). The menu is the user's choice of skill; picking forge loads it with that option's
   `args`, and a generic continue never enters forge by itself. `stop` → show the board, `ranking`
   as advice, ask.
8. Runtimes: Python missing → show `runtime.sh plan python`, install only after a yes. Node is
   only for sw-view; ask once (`_shared/references/runtime.md`).
9. Old graph schema → show `workspace.py upgrade` dry-run; `--apply` after a yes.
10. Explicit "forge" or task-progress request → sw-forge; it checks its own prerequisites.
11. Push/publish request, or "ship" by name: tracker configured (`workspace.py tracker get`) →
   sw-ship; else report Markdown delivery and offer `workspace.py tracker set --kind
   jira|github|gitlab ...` (`_shared/references/tracker.md`).
12. Work layout (`work_layout` per scope; `_shared/references/layout.md`). A request to switch,
   or "which layout fits": show `scripts/workspace.py layout set compact|layered` (a dry run:
   every move, nothing written), then `--apply` after the owner's yes. The script does the
   whole conversion; never move or rewrite the files yourself. `chosen: false` and `suggested`
   differs from `layout`: offer the switch once, with `reasons`. `conflicts` with `by: script`:
   rerun the switch for the current layout. `by: agent`: settle each as layout.md says before
   new work in the items it names; grouping features under an epic is the owner's decision.
13. Spec history (`spec_repo`; `_shared/references/checkpoint.md`, Where the history lives).
   "Do not push the spec with the code", "keep it local": `scripts/workspace.py repo set local`
   (dry run), `--apply` after a yes; `repo set shared` goes back. Relay its warning when the
   code repository already tracks spec files; never run `git rm` or `git add` yourself.
   Publishing still works in both modes.

## Stop when

Choice of scope or spec root, setup answers, stack lock, runtime install, upgrade, a layout
or spec-history switch (the dry run is shown, `--apply` waits for a yes), or `handoff.mode` is
`stop`. At most
two questions at routing time.

## Finish

Run `_shared/scripts/finish.py --skill sw-start --subject "<what changed>" --cwd <project>`.
Follow `_shared/references/handoff.md` for item selection, limits and every `handoff.mode`.
On `done`: Report the resulting state.

## Load only when

| Need | File |
| --- | --- |
| First-run questions, read-back, suggested replies | references/intake.md |
| Route table, edge states | references/routing.md |
| Register or legacy baseline present | references/brownfield.md |
| Adopt an existing repository or add a feature; discovery and reconciliation | ../sw-craft/references/repository-context.md |
| Existing code or feature; gap shapes | ../sw-craft/references/method.md |
| Foundation story: tooling questions, Makefile, AGENTS.md | _shared/references/foundation.md |
| Project or program; folders; manifest fields | references/layouts.md; references/manifest-schema.md |
| Work layout: choosing, switching, conflicts left for the agent | _shared/references/layout.md |
| Spec history with the code or local only; what git ignores | _shared/references/checkpoint.md |
| Step-back, reset, guarded transitions | _shared/references/lifecycle.md; scripts/transition.py --help |
| Several items in one station | _shared/references/parallel-writers.md |
| Hand-off details, stop rules; role boundary | _shared/references/handoff.md |
| Sign-off and flow settings | _shared/references/governance.md |
| A step above is unclear or a script errors | references/procedure.md |
