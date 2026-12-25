# Routing

Resolve the named item first, then read the fresh graph board for it. Do not apply a
scope-wide priority rule. A skill requested by name keeps that request and checks its
own prerequisites. Two roles, plus publishing and viewing:

| Station | Skill | What runs |
| --- | --- | --- |
| shape, spec, review | sw-craft | BA: sources, as-is, split, feature, tasks, then review |
| plan | sw-forge | Dev: detailed plan per task, prompts, task status |
| publish | sw-ship | optional: the project's tracker (Jira, GitHub, GitLab), only when asked |

| Evidence | Route |
| --- | --- |
| No workspace | Confirm the shape and setup, then the requested step (sources, or an idea brief). |
| A request to list, add or reorder groups | Stay in sw-start: `workspace.py group list|add|order` (`_shared/references/chain.md`). Moving a feature between groups is `record.py regroup`, on the owner's word. |
| A request about milestones or tags ("what is in m1", "move FEAT-004 to m2", "tag it beta") | Stay in sw-start: `workspace.py milestone list|add|order`, `workspace.py label list`, `record.py label FEAT-NNN --milestone m2 --add beta` (`_shared/references/chain.md`, Milestones and tags). |
| The app's frame ("set up the layout", "navigation between screens", "skeleton") | Stay in sw-start: `skeleton.py status`, then `questions` and `set` (`_shared/references/skeleton.md`); reserve them here with the foundation (`skeleton.py reserve`); sw-craft drafts and reviews them. |
| Material to add ("import this folder", "here are more documents", "add material") | sw-craft batch intake: `../sw-craft/scripts/intake.py preflight`, then `plan` and the batch loop (`../sw-craft/references/intake-batches.md`). Already-imported material is skipped by hash; changed files become new versions. |
| A change to a feature ("change FEAT-004", "the refund window is now 30 days") | sw-craft: `record.py change --of FEAT-NNN` takes the path (`_shared/references/chain.md`, Changes). |
| "Draw", "diagram", "illustrate" or "a picture of" a feature, criteria, a group or the project ("draw FEAT-004", "draw the architecture") | sw-craft draw on request (`../sw-craft/references/draw-on-request.md`), in any state and both audiences; in `agents` the person then says whether and where to save it. "Show me" without one of those words is the row below. |
| "Show me", "see it running", a feature just verified | sw-forge `forge.py preview --feat FEAT-NNN`; start the app only after the person's yes. "Show me" the board, dashboard or progress goes to sw-view (the console row). |
| Missing, stale or older graph | Rebuild it (`graph.py build`); the graph is derived, so nothing asks. |
| Sources registered or imported, nothing shaped | sw-craft intake and shape (references/brownfield.md); `action` names the step. |
| Code beside or inside the workspace, no specs yet; or a request to analyse, change, fix or complete existing behaviour | sw-craft as-is: register code roots, light inventory, then a gap table for the chosen feature. |
| "continue", "next", "go on", "resume" with no item | Follow `handoff` from `start.py` (`_shared/references/handoff.md`): under `flow: auto` run its `next_skill` for its `items`, station by station, until a human decision or a blocker. |
| Only planning work remains; no BA work is runnable | `handoff` is `stop` with a `menu`: show the returned `menu` as it is. The role boundary: `_shared/references/handoff.md`. |
| Partial plan after forge | `plan/in-progress` is a deliberate stop point. Forge's hand-off ends with a `menu` and its `ask` (`_shared/references/handoff.md`, Next step menu), naming the planned and pending tasks and "say forge to continue". |
| Several active candidates at different stations | Under `flow: auto` the whole-scope run takes them station by station (`handoff`). Otherwise, or when `handoff` stops, show the board and the ranked top three with reasons (advice only), then ask which item. |
| Every active item in one station | Same skill for all: `start.py` answers `batch sw-<station>` for a sw-craft station. Offer the batch in parallel (default) or one pick; sw-craft runs them as one `batch.py` run, one worker per FEAT when the host can (`_shared/references/parallel-writers.md`). Plans are never batched: one sw-forge session plans one feature, and other people or sessions plan other free features at the same time, each claiming its tasks (`sw-forge/references/scope-gate.md`, Claims and take-over). |
| Reserved features with no feature (a new split, or a reopened slice) | sw-craft features round for the current group. |
| One reserved accepted feature | sw-craft feature, not started. |
| Named draft, including open questions | sw-craft feature. |
| Submitted feature, stale or invalidated approval | sw-craft review; accept in plain words (a formal sign-off is optional). |
| Accepted, tasks confirmed, no current passing plan | Eligible for sw-forge; invite an explicit planning request, the current milestone's features first. Generic resume stays in BA. |
| Accepted, tasks missing, stale or unconfirmed (`tasks` station); never version 1 (`origin: as-is`), which has no tasks | sw-craft, also from a generic continue and while other features are planned or built. It writes or fixes this feature's `## Tasks` section (`chain.py gate tasks --feat FEAT-NNN`; never held by the foundation, a skeleton or a plan), stamps it (`chain.py tasks-stamp FEAT-NNN`) and confirms it (`chain.py confirm FEAT-NNN --tasks --by …`). The feature can then be planned without waiting for its siblings; sw-forge refuses until then. |
| Passing plan, no publication request | Markdown delivery is complete; stay in plan. The user may say "forge" for another feature. |
| Explicit publication request, accepted feature | In `agents`: say publishing is off (`_shared/references/audience.md`). Tracker configured: sw-ship (asks the level, then a dry-run, then a fresh yes). Otherwise Markdown is delivered; offer `scripts/workspace.py tracker set --kind jira|github|gitlab ...`. |
| Accepted or published feature, wording change | sw-craft: `record.py change` (in place while untouched, else a nested CR under the same feature). |
| Task status or evidence requested | sw-forge (`forge.py status` in its own folder). |
| A question about an item that asks for no write ("explain FEAT-004", "why does BR-002 exist", "what if the window is 30 days", "what is missing before we plan it") | sw-explain: `../sw-explain/scripts/explain.py pack <ref>`, answered in its six parts. It writes nothing; a write the answer names waits for the person's request. |
| Dashboard, overview, console, a decisions inbox, the trace or missing links in a browser, metrics | When every project is `agents`: say the console is off (`_shared/references/audience.md`) and show `chain.py status` or `recap.py feature`. Otherwise sw-view. The agent never advances an item through it; the person may, from the page, through the kit's own scripts. |
| Published-text amendment | `record.py change`; stop when the CR's base hash no longer matches the feature. |
| Withdrawn or superseded item | Excluded from the active board; its trace tombstone stays. |
| Conflicting decisions or an incomplete transaction | Unknown or blocked; inspect the evidence, never guess a route. |

Questions in a draft are specification work, not implicit submission. Several eligible items
need a target selection. Stored destination preferences never authorize writes or force
publication. Ordinary completion asks no destination question. Withdrawn IDs stay tombstones.
Whether to run on (`flow`) and how approval works: _shared/references/governance.md;
the hand-off after each station: _shared/references/handoff.md.
