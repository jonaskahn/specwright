---
name: sw-forge
description: Detects the current state of accepted work, then asks before planning: one task, a set of tasks, one feature (story), or the features of a group. Suggests how to cut a feature into plans by size, then writes detailed implementation plans and session-sized prompts from accepted stories and confirmed tasks. Use when planning FEAT-001, generating task order or prompts, or recording task progress and evidence. With no feature named, shows a scope menu instead of planning everything. Do NOT use for stories or task definitions (use sw-craft), publishing (use sw-ship), or writing code.
---

# sw-forge

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md (the host's skill base directory). `_shared/…` is this skill's bundled copy, `<skill folder>/_shared/…`; there is no `skills/_shared/` beside the skills. Never look for these files from the project's working directory.

The Dev role. Read an accepted story, write the detailed plan, stop. No code, no test run, no
write to a code root.

Read first, once per session: `_shared/references/kernel.md`, `_shared/references/station.md`. Artifacts follow `_shared/references/agent-style.md`.
Every other file only when a step or a table below names it.

## Writes

`work/<group>/FEAT-NNN/plans/*.plan.md` (one plan for the feature, or one per task or set of
tasks; `covers:` in its front matter says which), `work/<group>/FEAT-NNN/plans/prompts/`
(derived), the `Status:` and `Evidence:` lines of its own tasks in
`work/<group>/FEAT-NNN/FEAT-NNN.tasks.md`, and the `status:` of the plans and the story, which
follow the tasks through `scripts/forge.py plan|status`. When the owner decides a deferred
foundation here, the
`tooling` answers in `stack.yaml` through `_shared/scripts/foundation.py set` (nothing else).

## Steps

Read before you open: `_shared/scripts/recap.py feature FEAT-NNN` (or `task TASK-NNN-N`, `group <name>`) answers where an item stands; open a story, tasks file or plan only to edit or quote it (`_shared/references/capabilities/knowledge.md`).

1. `scripts/forge.py scope` — detect the current state without writing anything: whether each
   accepted feature has tasks, a plan, in-flight work or blockers, plus the wave suggestion.
2. `scripts/tasks.py --feat FEAT-NNN` — refuse a feature that is not accepted with a current
   approval, or whose tasks are missing, unconfirmed or stale against the story
   (`_shared/scripts/chain.py gate plans --feat FEAT-NNN`). The gate is the feature's own
   story and tasks, once every story of its group is accepted; no sibling's tasks hold it
   back, so a feature is planned as soon as its own tasks are confirmed. The rules below
   still apply: one plan at a time, no new plan while a plan has an unfinished task. Not passing → send the user back to sw-craft
   (`_shared/references/chain.md`).
3. `scripts/forge.py scope` gate: one named, eligible feature with a clean state proceeds; its own
   in-flight work or an existing plan stops for a confirm first; otherwise the scope menu (the next
   feature recommended). **One plan at a time:** no other feature is planned while a plan has a
   task that is not done (`open_plans`); finish it first. **Depends on means complete first:** a
   feature waits until every feature it depends on is done; it shows as not eligible, never as a
   confirm.
   **Stack.** `gate: stack` means a selected feature writes code and the stack is not locked:
   run the stack advisor or lock the proposed stack with `stack.options`
   (`_shared/references/stack-advisor.md`) before any plan.
   **Foundation.** `gate: foundation` means the owner put the foundation decision off at
   sw-start or sw-craft and a selected feature writes code. Ask once, with `foundation.options`
   (set up now, decline, not now) and the `foundation.waiting` features, before anything else
   (`_shared/references/foundation.md`, Decide later). Set up now →
   `_shared/scripts/foundation.py questions` and `set`, then sw-craft drafts and reviews
   FEAT-000 and forge plans it first. Decline → `_shared/scripts/foundation.py set --decline`. Not now → rerun `forge.py scope … --foundation-later`.
   **Plan scope (suggest, then ask).** A plan covers a whole feature, one task, or a set of
   tasks; how much work there is decides. Each feature carries `plan_size` from a scan of its
   open tasks against the `session` budget, with the plan files it suggests (`plans`):
   `whole` (all tasks fit one session → one `FEAT-NNN.plan.md`, `covers: all`), `groups`
   (together they pass it → several plans, each covering a set of tasks bundled in wave order:
   `FEAT-NNN--part-1.plan.md`, `covers: [TASK-NNN-1, TASK-NNN-2]`), `by-task` (no two fit
   together → `TASK-NNN-k.plan.md` each), `split` (one task alone passes it → back to sw-craft
   to split it first). Show the suggestion with its reason in one line per feature and ask
   once. The user's command wins over the suggestion: "plan FEAT-001" plans the whole story,
   "plan TASK-001-2" plans that task only. Every task is covered by at most one plan (lint
   L-051); a plan goes stale only when a task it covers changes.
   **One feature per run.** Several features selected (`--group <name>`, `--all`) → plan the recommended
   one; the others follow, one at a time, once its tasks are done (`references/procedure.md`,
   Several features).
4. `graph.py context FEAT-NNN`; read only the listed files, the diagram and every local
    visual. Read code roots read-only to check a claim; never write there.
   Existing root docs or plans not linked yet → use sw-craft's repository-context procedure,
   not an automatic import or replacement plan. Ask with evidence and options for missing
   decisions in any state; leave unanswered choices open and plan only independent work.
5. Plan from `assets/plan.md`, then **one section per task** (`### TASK-NNN-k`) answering only
   for that task: exact files to create or change (`<code-root>/<path> (new|changed)`; a new
   file only when its parent folder exists under a registered code root, otherwise stop and
   ask), the change described concretely enough to apply without judgement and
   the tests that prove it (`references/plan-detail.md`): Context once (approach, files to read
   first, commands, shared shapes), Feature DoD, then Files, Change and Tests per task. Never
   copy the task's Do, Done when or Stop and ask if, or the criteria: the prompt joins them.
   Two tasks changing one file depend on each other. A claim about code needs a `path:line`
   anchor read from a registered code root, else `UNKNOWN`.
   `scripts/tasks.py --mark-ready` refuses until this plan exists.
6. Tasks as the BA wrote them are the contract (except an over-budget task, which goes back to
   sw-craft for a split, below): do not re-number, re-scope or re-layer. Set
   each task's `Status: planned` as its plan section is written (`scripts/forge.py plan`), and
   keep one section per active task (`scripts/tasks.py --feat FEAT-NNN` reports the plan, too).
   A task too big for one coding session (it touches more files than the project's `session`
   budget: small 4, medium 8, large 15) is not planned as is: ask the BA, or with their yes
   in sw-craft, split it into tasks that each end testable.
7. `_shared/scripts/finish.py` writes the prompts (`scripts/task_prompts.py`) for ready
   tasks: one `TASK-*.md` per task and `SESSION-n.md` files that pack them by the `session`
   budget (a small feature becomes one session); its output carries the stack check. Every
   session file ends with a generated last step, "write the status back" (task, plan, feature,
   `INDEX.md` boards; `references/task-prompts.md`): never remove or reword it. Run `_shared/scripts/stack.py check --feat
   FEAT-NNN` directly only when you need the findings on their own.
8. Status follows the tasks (`_shared/references/status-map.md`): after `forge.py plan` or
   `forge.py status`, a plan is `ready` once every task it covers is planned, the story is
   `in-development` once a task starts and `done` when every task is `done` **and** every
   acceptance criterion has evidence **and**, for a plan with a `## Verify` section, the whole
   gate was reported with `forge.py verify` (below). Never edit these by
   hand. Once the project has data files, both commands rebuild them, so an open console
   shows the new state within seconds.

Decisions made while planning: record them as DEC (affecting the FEAT) and send the
change up the chain: story first, then tasks, then this plan (`_shared/references/chain.md`).
After updating the plan for a decision, `_shared/scripts/chain.py apply DEC-NNN --to FEAT-NNN
--layer plan`. `chain.py status` must show nothing stale or pending before prompts are handed
over.

## Status loop

    scripts/forge.py status TASK-001-1 in-progress
    scripts/forge.py status TASK-001-1 done --check format=0 --check lint=0 --check test=0 \
        --evidence "make test → 42 passed, exit 0"
    scripts/forge.py status TASK-001-1 blocked --reason "BR-001 undefined for tiers above 3"
    scripts/forge.py verify --feat FEAT-001 --check format=0 --check lint=0 --check test=0 \
        --check coverage=0 --check gate=0 --dod --evidence "make check → green, 91% coverage"

`planned` is set when the plan section exists. `done` needs evidence and, when the plan has a
`## Verify` section, an exit code of 0 for each task-level check it names (format, lint, test);
the command refuses a missing or failing one. Once every task is done, `verify` takes the whole
gate, coverage included, and `--dod` after each Feature DoD line was checked; only then is the
story `done`. Before that, a task that changes clears the record; after it, the feature is built
and its tasks no longer move (a change is an increment, `record.py increment`). The builder runs the commands;
sw-forge never does. A story never reaches `done` while a task is open or an acceptance
criterion has no evidence. Mark a whole story at
once with `scripts/forge.py plan --feat FEAT-NNN`.

## Stop when

Feature not accepted; tasks stale; a planned task with no plan section; plan/story conflict; tasks break
the locked stack; a change request must be applied first; in-flight work or an existing plan
until the user confirms what to plan.

## Finish

Run `_shared/scripts/finish.py --skill sw-forge --subject "<FEAT-NNN> plan" --cwd <project>`.
Follow `_shared/references/handoff.md` for item selection, limits and every `handoff.mode`.
`finish.py` also reports `newly_ready`: the items that became startable since the last build. Name them in the reply.
On `done`: Report the targeted code roots, plan and prompts. Implementation runs one `SESSION-n.md` at a time (each ends by writing the status back), in the order of `work/<group>/FEAT-NNN/plans/prompts/_order.md`.
Then always ask `handoff.ask` with its `menu`: implement now (follow the session prompt here, or hand it to another agent), plan the next feature, craft the next story, or later.
A problem the story or tasks own (a criterion that cannot be built, tasks that contradict the story) is handed back to sw-craft, never worked around (`handoff.md` "Hand back").
A built feature (`done`) never changes in place: a change to it is `record.py increment --of FEAT-NNN --title "<change>"`, a new feature planned like any other.

## Load only when

| Need | File |
| --- | --- |
| Task field rules, examples | references/task-format.md |
| Detailed plan sections, wording | references/plan-detail.md |
| Stack lock, changes, check | references/stack.md |
| Agent prompt layout | references/task-prompts.md |
| Scope detection, gate and waves | references/scope-gate.md |
| Deferred foundation decision | _shared/references/foundation.md |
| Groups, rounds, plan coverage (`covers:`), what makes a plan stale | _shared/references/chain.md |
| Several features; how status reaches the console | _shared/references/parallel-writers.md |
| A feature another project builds against (Contract); waiting across projects | _shared/references/projects.md |
| A step above is unclear or a script errors | references/procedure.md |
