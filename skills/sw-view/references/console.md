# The console

A Svelte project, packed in `assets/console.zip`, built on the user's machine with Node 24
and served by `scripts/view.py`. It reads generated metadata from `data/*.json`, which the server takes from
`.metadata/generated/data/`, and selected documents through the same server’s read-only `/doc/` route.
It makes no external network request, and its page policy allows scripts, styles,
images, fonts and fetches from its own address only.

## Actions

When the server lets the page write (`/api/session` says `edit`), a feature page and the
preview panel of a feature, question, task or decision show **You can**: the actions the server
offers for that item (`/api/options`), each enabled or disabled with its reason. An action opens a
dialog in three steps: the form (an answer, a reason, the effect on each feature), **Check**
(the kit's script runs on a throwaway copy; the dialog shows what it would change or the refusal),
then **Confirm** (the same script on the real workspace). The list comes in working order: the next step first (the
main button), then other actions, then **Go back** moves, and **Not yet** folds the actions that
cannot run with their reasons. A built feature offers only **Request a change** (an increment). Started with `--read-only`, from a static copy or in dev mode, the page
shows no actions and looks as before.

## Screens

Four places in the sidebar, and two kinds of page reached from them. Every page links to the
ones it is connected to, so no item is more than two clicks from Home.

| Screen | Shows |
| --- | --- |
| Home | The dashboard. **Now**: the group the project works on, its round (stories, then feature by feature, then all tasks confirmed) and the next step in one sentence. **Stages**: inputs, analysis, work, records, one number each. **How far along**: five rings (stories accepted, tasks confirmed, criteria with a task, tasks planned, tasks built), the tasks by status as one bar, and three counts (open questions, blocked, checks failing); each opens the page behind it. **Groups**: a card per group in work order with three meters (stories accepted, tasks confirmed, tasks built) and its open and blocked counts. **Needs you**: a story that is blocked, fails a check or waits on a question, and a task marked blocked. **Open questions** with the features each holds back. **Recently opened** pages. |
| Work | A Jira-style board. A summary and a Needs attention panel (folded by default to its title and count; a click opens the cards), then one horizontal lane per group, in work order (in a program: a heading per project, its groups below), with a row per story and five status columns. A group or a story name opens its page. A group folds to its header and a story folds to one line (name, state, progress, and a task count per status); Fold stories and Fold groups do it for all at once, and the folded set is kept in the address. |
| Features | Every feature with its place on the lifecycle; View reads the story. A Manual tests column shows the case count and whether they are ready to test, out of date or have gaps. |
| Records | Questions, decisions, change requests, amendments, each with the features it affects as links. |
| Group page | Reached from Home, the sidebar's group list, a board lane or a feature. Goal, round, next step, the three meters, the features by wave (state, story and tasks state, what each waits for, tasks built) and the records that name one of them. Arrows step to the group before and after in work order. |
| Feature page | Reached from anywhere a feature is named. A trail (Home / group / feature), arrows to the feature before and after in its group, then **Connected to**: its group, what it waits for and what needs it (each marked built first or contract only, with waiting or ready, and linked across projects), story · tasks · plans state, questions and decisions, and what it was written from. Below: checks that fail, its own trace map, acceptance criteria, tasks, **Manual tests** (cases by type and priority, criteria covered, a note when the story changed after they were written or a criterion has no case; sw-proof writes them), and every link the graph holds. |

There is no graph, quality or tasks page. A feature's trace map, its failing checks and its
tasks are on the feature page; all tasks by status are on Work. An old address (`#/graph`,
`#/quality`, `#/tasks`, `#/tree`) lands on the page that took over, and `#/graph/<feature>` on
that feature's page.

The sidebar also lists the groups in work order, each with its round and built count, so any
group is one click away from every page.

Status is shown by a shape (circle with check, diamond, triangle, square, hollow circle) and
a word, never by colour alone. `Ctrl/Cmd+K` opens a palette that jumps to a page, a group, a recently opened page or any item; a task, criterion or record opens the page it lives on with the item in the preview. Theme, accent and density are kept in the browser (`specwright-*` keys).

## The board

The page opens with a summary (stories, tasks done as a bar with a word and count for each
status, and blocked work), then a "Needs attention" panel: a blocked task, an open question or
change request, a failing lint gate, a criterion no task covers. Each card is a link to the item.

A lane is a group; lanes follow the work order of `project.yaml`, and a lane head shows the
group's goal and its round (stories, tasks, done). Its columns are the five task statuses, each headed by its shape, word and
the number of tasks in it. Each row is a story card (state, its wave in the group, a progress bar, its acceptance
criteria with "2 tasks", "Met" or "No task", and the command that moves it on, which copies on
click); each task is a card in the column of the status its plan records, with the criteria it
implements. A task that names a story no file lists has a lane of its own, so nothing is
dropped. A group with no story draws no lane. "Collapse all" folds every lane.

Gaps are said in words where they occur: a criterion no task implements reads "No task"; a task
that implements no criterion reads "Not tied to an acceptance criterion"; a task the graph knows
but `tasks.json` does not reads "Status not recorded". Choosing a criterion lights the tasks that
implement it and dims the rest. Retired (superseded or withdrawn) stories are hidden until "Show
retired stories" is on; withdrawn tasks are never shown. The text filter, group select, order
(identifier, or blocked first, from the Blocked card), retired switch and the folded lanes are
all kept in the address, so a reload or a pasted link returns to them.

## Preview and tables

Pressing View on a table row or board card, or the eye on a trace map card, opens the
preview on the right (choosing a graph card only lights its chain): the item's Markdown file with its own line marked, a PDF in the browser's viewer, an image,
or a link file's address as text. It has an outline of the document, a Connections tab with the
graph's links, and a Details tab. The address keeps the choice (`?pk=REF:AC-001-2`), so a reload or
a pasted link returns to it; Esc closes it and the dock button keeps it beside the page. Markdown
is drawn from a small reader that never produces HTML: raw HTML in a document stays text, and only
`http`, `https` and `mailto` links are followed. Documents come from the server's `/doc/` route, so
file contents need `view.py serve`.

A diagram that sw-craft drew is an SVG, embedded in its story as an image under UI/UX: it shows
inline in the story's preview, and clicking it opens the file at full width. A feature's Details
tab lists its pictures, so one that is drawn but not yet embedded (an approved story) is still one
click away. An HTML diagram is not previewed; only Markdown, PDF and images open.

A story's preview draws its acceptance criteria as cards, or as a table with Given, When and Then
columns (the Cards or Table choice is kept in this browser and used for tasks too). Chips filter them by kind, with counts. The kind, the
shared background and the value chips are worked out when the file is read; the story is not edited.

- **Kind:** validation when the title or outcome is a refusal or an error, interface when it is a
  display rule, happy path for any other criterion written in steps, and free text for one that is not.
- **Background:** a Given that three or more criteria share is shown once, naming the criteria it
  applies to, and is left off their cards.
- **Values:** quoted text in a step is set as a value chip. A criterion that does not read as steps
  keeps its text as written.

A plan's task file gets the same treatment: a "Tasks" heading with a count, chips for each layer, and
cards or the table. A card shows Do, Done when, Traces to, Depends on, Visuals and Stop and ask
if, and leaves out a field that says only "None". A task marked `[P]` carries a Parallel marker. A
task whose lines are not labelled keeps its text as written.

Every table has a filter, facet selects, sortable headers and pages of 25, 50 or 100 rows, and its
state is kept in the address (`t.<table>.q`, `.f.<column>`, `.s`, `.p`, `.n`).

## The trace map

Left to right: business objective, group, feature, acceptance criterion, task. A feature belongs to exactly one group (its folder)
and names the business objectives it serves itself; a group is a label for work order, so it
needs no objective of its own. Choosing an item lights up
everything it connects to, above and below. Only links the data holds are drawn. Where one is
missing, a dashed placeholder says so ("No objective yet", "No task covers this criterion") and names
the skill that fills it, because the console only reads. The map on a feature page shows the chain around that feature only. Jira issue keys come from the identifier registry and
show on mapped items. Tasks remain local unless the user explicitly chooses task publication
through sw-ship; a task key alone never proves current publication or completion.

## Live updates

The page polls the server's `/live` every two seconds while its tab is visible. The answer
holds each project's open run (the batch sw-craft or sw-forge is working through) and one heartbeat per item, plus a
stamp that moves when either or the data index changes; nothing is fetched again while the
stamp stands still.

- **Top bar:** one line per open run: the round, its group, how many items are working, done
  and failed. It links to Work.
- **Beside a feature** (Work card, Features row, group page, feature page): Working (a diamond,
  with the worker's note on hover; not checked yet), Check failed (a triangle, with the reason)
  or Just updated (a check: settled, and the data on the page already shows it). These sit
  beside the state pill and never replace it. They go when the run finishes.
- **The data** reloads quietly, without a loading screen, when the index digest differs from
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
