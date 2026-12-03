# Routing

Resolve the named item first, then read the fresh graph board for it. Do not apply a
scope-wide priority rule. A skill requested by name keeps that request and checks its
own prerequisites. Two roles, five skills:

| Station | Skill | What runs |
| --- | --- | --- |
| shape, spec, review | sw-craft | BA: sources, as-is, split, story, tasks, then review |
| plan | sw-forge | Dev: detailed plan per task, prompts, task status |
| publish | sw-ship | optional: the project's tracker (Jira, GitHub, GitLab), only when asked |

| Evidence | Route |
| --- | --- |
| No workspace | Confirm the shape, the work layout and setup, then the requested step (sources, or an idea brief). |
| A request to switch the work layout, or to say which one fits | Stay in sw-start: `workspace.py layout get`, then the `layout set` dry run, `--apply` after a yes (`_shared/references/layout.md`). The script converts; the agent only settles `by: agent` conflicts. |
| `work_layout.conflicts` is not empty | `by: script`: rerun the switch for the current layout. `by: agent`: settle them before new work in the named items (`_shared/references/layout.md`, After a switch). |
| Missing or incompatible graph schema | Show the upgrade dry-run; migrate only after agreement. |
| Stale graph | Rebuild as bounded maintenance; this is not a workspace upgrade. |
| Sources registered or imported, nothing shaped | sw-craft intake and shape (references/brownfield.md); `action` names the step. |
| Code beside or inside the workspace, no specs yet; or a request to analyse, change, fix or complete existing behaviour | sw-craft as-is: register code roots, light inventory, then a gap table for the chosen feature. |
| "continue", "next", "go on", "resume" with no item | Follow `handoff` from `start.py` (`_shared/references/handoff.md`): under `flow: auto` run its `next_skill` for its `items`, station by station, until a human decision or a blocker. |
| Only planning work remains; no BA work is runnable | `handoff` is `stop` with a `menu`: offer plan with forge, view board, publish (only when configured), stop here. A generic continue never enters forge by itself; the user's menu choice is the Dev request. |
| Partial plan after forge | `plan/in-progress` is a deliberate stop point; forge's hand-off is `done` with planned/pending tasks and "say forge to continue". |
| Several active candidates at different stations | Under `flow: auto` the whole-scope run takes them station by station (`handoff`). Otherwise, or when `handoff` stops, show the board and the ranked top three with reasons (advice only), then ask which item. |
| Every active item in one station | Same skill for all: `start.py` answers `batch sw-<station>`; offer the batch in parallel (default) or one pick; sw-craft fans out one worker per FEAT (`_shared/references/parallel-writers.md`); sw-forge plans one feature at a time (`sw-forge/references/scope-gate.md`, Order). |
| Draft epic or reopened slice | sw-craft shape. In the compact layout an epic is a group and never routes anywhere. |
| One reserved accepted feature | sw-craft story, not started. |
| Named draft, including open questions | sw-craft story. |
| Submitted feature, stale or invalidated approval | sw-craft review; accept in plain words, or formal sign-off when `signoff: required`. |
| Accepted, tasks written, no current passing plan | Eligible for sw-forge; invite an explicit planning request. Generic resume stays within BA. |
| Compact: accepted, no tasks file yet | sw-craft writes the tasks and confirms them (`chain.py confirm FEAT-NNN --tasks`); sw-forge refuses until then. |
| Passing plan, no publication request | Markdown delivery complete; stay in plan. The user may say "forge" for another feature. |
| Explicit publication request, accepted story | Tracker configured: sw-ship (asks the level, then a dry-run, then a fresh yes). Otherwise Markdown is delivered; offer `scripts/workspace.py tracker set --kind jira|github|gitlab ...`. |
| Published feature, wording change | sw-craft opens a `CR-NNN`; never an in-place edit. |
| Task status or evidence requested | sw-forge (`forge.py status` in its own folder). |
| Dashboard, overview, console, graph in a browser, metrics | sw-view; it only reads and never advances a stage. |
| Published-text amendment | Stop until a current supplied baseline and a current CR exist. |
| Withdrawn or superseded item | Excluded from the active board; its trace tombstone stays. |
| Conflicting decisions or an incomplete transaction | Unknown or blocked; inspect the evidence, never guess a route. |

Questions in a draft are specification work, not implicit submission. Several eligible items
require a target selection. Stored destination preferences never authorize writes or force
publication. Ordinary completion asks no destination question. Withdrawn IDs stay tombstones.
Whether to run on (`flow`) and how approval works (`signoff`): _shared/references/governance.md;
the hand-off after each station: _shared/references/handoff.md.
