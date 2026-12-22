# The console

A Svelte project, packed in `assets/console.zip`, built on the user's machine with Node 24
and served by `scripts/view.py`. It reads generated metadata from `data/*.json`, which the server takes from
`.metadata/generated/data/`, and selected documents through the same server’s read-only `/doc/` route.
It makes no external network request. Its page policy allows scripts, styles, images, fonts and
fetches from its own address only.

## Actions

When the server lets the page write (`/api/session` says `edit`), each item offers what the
person may do to it, as the server lists it (`/api/options`): the feature page's **Next step**
box (the next step first as the main button, then other moves, "Go back" moves last, and
**Not yet** with each reason), the main button of a decision card, and the details drawer of a
question, task or decision. An action opens a sheet in three steps: the form, **Check** (the
kit's script runs on a throwaway copy; the sheet shows what it would change, or the refusal in
the script's own words), then **Confirm** (the same script on the real workspace).

The form suggests only what the data holds. Answering a question offers the options sw-craft
wrote when it asked, with the suggested one marked and its reason (`record.py q new --option
… --default B --default-why …`). It never applies a suggestion for the person. It asks for the
change in each affected feature (no wording change, or the current and new wording) and folds
sign-off details away unless the project needs them. Setting a task blocked offers the open
questions and unmet waits of its feature as ready reasons. Agreeing a purpose shows the idea's
Purpose card and binds the agreement to the brief's hash as shown (`discover.py agree`); a brief
that changed since is refused. Marking a decision taken in starts on a feature that has not yet.
A step only the agent can record (accepting the split of an agreed idea) offers a ready request
to copy to the agent instead of a button. A built feature offers only **Request a change** (a
nested CR under the same feature). Started with `--read-only`, from a static copy or in dev
mode, the page shows no action buttons.

## Layout

The top bar is the main menu: what to look at (Home, Decisions, Work, Features, Records,
Trace), with the count of decisions waiting on a person. The sidebar is the place: the program,
each project with its groups in its own work order (a round mark, NOW on the current one, done
over total features), and in a program the group names the projects share. Picking a project
narrows every screen to it. Picking a group narrows every list to it and shows as a chip that
clears it. Shortcuts count what needs a person, blocked features, waits on another project and
missing links for the place picked. On a small screen the sidebar is a drawer and the menu a
tab bar at the bottom.

An ID needs no project prefix inside its own project (or when there is one project); anywhere
else it carries the prefix in the project's colour. Every ID opens the details drawer.

## Screens

| Screen | Shows |
| --- | --- |
| Home | Where the work stands by station, then the **project map**: the project at the centre with its feature and group counts, its groups in work order split across both sides (each with its feature count, the one being worked on tagged *Working now*), and each group's features with stage and status in words and a milestone tag (*Milestone M1* or *No milestone*), features with a milestone first. The decision to take first (blocking items first, then what frees the most features), with its button. Four counts that open the list behind them: decisions, blocked features, waits on another project, missing links. Per project, its current group and round. Agents working now: each agent that names itself, its item, what it is doing and its last step, marked working or quiet (no note for an hour: maybe out of tokens; another agent carries it on once you say so in its chat). The next decisions, what was finished lately and who did it, and the recent activity: who did what to which item, from every writing script, the agents' own notes and your console actions (`activity.json`). The console only reports agents; it never locks, starts or hands over work. |
| Decisions | Everything that waits on a person, blocking first, the earliest stops of the rail leading: purposes to agree, agreed ideas whose split waits, questions to answer, features to accept, tasks to confirm, plans to mark ready, slices to accept, decisions a feature has not taken in. Each says how many features it holds back, since when, and what must happen first. |
| Work | All groups as cards (a group name across projects, each project's position, round and progress, blocked, cross-project waits, needs you), or one group: per project its round, then the features of each project as lanes by wave, or the group's tasks by status (planned, in progress, blocked, done) with a layer filter. Arrows and a picker step between groups. |
| Features | Every feature as a card: station track, tasks done, waits across projects, missing links, open questions. |
| Records | Idea briefs (agreed or not, their slices and the features shaped from them), questions, decisions (and the features that have not taken one in) and change requests, with the features each affects. |
| Trace | **Browse**: columns from a group to its features, criteria, tasks and the plan that covers each task; each column filters and can show only missing links. **Missing links**: every criterion no task covers and every task in no plan, each with the prompt that fixes it (sw-craft or sw-forge), ready to copy. |
| Feature page | Its stations and tracker key, then a **Map / Details** switch (kept in the browser). **Map** shows the feature on a mind map across the full width: the feature at the centre with branches for its sources, acceptance criteria, tasks, questions, decisions and change requests, plus dependencies, diagrams, assets, the tracker issue, manual test cases and code links when it has them. **Details** shows the cards: each criterion with the tasks that build it and the plan of each task, the tasks with their status and why one is blocked, manual tests (sw-proof). Beside it: the next step, who worked on it (one line per step: feature, tasks, plan, build..., with the agents and you, and any agent on it now), what it waits for (questions, decisions not taken in, built first, contract only, met or not), what needs it, the same slice in other projects, and its records. Its **history**: every change to its feature, tasks, plans and manual tests, newest first, filterable by file: who (the person), via which agent, what (created, the script's verb, edited outside the kit, moved, from git), when, and the content hash before and after (`activity.json` `history`). |

## Mind maps

Both maps sit on the same canvas. Drag to pan; pinch, or Ctrl + scroll, to zoom (plain scroll
scrolls the page). **Fit to frame** shows the whole map; **Full screen** fills the screen. The
map refits and recentres whenever the canvas changes size (entering or leaving full screen, a
window or sidebar width change), measured as it happens. Each branch and item folds and opens;
a folded one says how many items it hides, and items that have items of their own start
folded. Pressing an item opens its details drawer, or its file in the preview; a group opens
its Work page. In full screen, pressing an item leaves full screen first so its details show.

The details drawer and the floating preview close on a click outside them. They stay open while
the map is dragged, when a click opens another item or file (the popup switches to it), and
while the preview is docked beside the page.

Every item's details drawer and its preview carry the same **History** (a feature, task, plan,
criterion, question, decision, change or idea brief): a task shows the lines about it (its status,
who planned it) and who wrote its tasks file; a record, its own file. There is no history page:
history lives on its item.

Every list (decisions, features, records, groups, missing links) has the same toolkit: a search,
filters, toggles, a sort, chips that name what narrows the list, and pages of 12 to 96 cards.

There is no graph or board page any more: an old address (`#/overview`, `#/board`, `#/groups/…`,
`#/graph/…`, `#/tasks`, `#/quality`) lands on the screen that took over.

Status is shown by a shape and a word, never by colour alone. `Ctrl/Cmd+K` (or `/`) opens a
search over pages, groups, features, records, tasks, criteria and plans. Theme, accent and
density are kept in the browser (`specwright-*` keys).

## Document preview

**Read** in the details drawer, or **Read the feature** on a feature page, opens the item's
Markdown file beside the page, with its own line marked: a feature's acceptance criteria as cards
or a table, a plan's tasks the same way, an outline, its connections and details. Documents come
from the server's read-only `/doc/` route, so file contents need `view.py serve`. A small reader
draws Markdown and never produces HTML. It follows only `http`, `https` and `mailto` links.

## Live updates

The page polls the server's `/live` every two seconds while its tab is visible. The answer
holds each project's open run (the batch sw-craft or sw-forge is working through) and one heartbeat per item, plus a
stamp that moves when either one or the data index changes. Nothing is fetched again while the
stamp stands still.

- **Top bar:** one line per open run: the round, its group, how many items are working, done
  and failed. It links to Work.
- **Beside a feature** (its card on Work and Features, and its page): Working (a diamond,
  with the worker's note on hover; not checked yet), Check failed (a triangle, with the reason)
  or Just updated (a check: returned, and the data on the page already shows it). These sit
  beside the state pill and never replace it. They go when the run finishes.
- **The data** reloads without a loading screen when the index digest differs from
  the one on the page: after a run settles an item, or `forge.py status` and `forge.py plan`
  record a task. A load that comes back incomplete keeps the page as it was; the next poll
  tries again.

A plain static server (`view.py prepare` prints the command) or the dev server has no `/live`:
the page then polls `data/index.json` alone, so data still updates but no heartbeat shows.

## Adapting it

The console in `<spec root>/console/` is ordinary source. `view.py dev` runs its dev server
with hot reload against the real data. Local edits are kept: `prepare` refuses to overwrite
them without `--force`. The data contract in `console/contract/` is generated from the
Python format and replaced on every upgrade.
