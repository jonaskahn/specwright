# The console

A Svelte project, packed in `assets/console.zip`, built on the user's machine with Node 24
and served by `scripts/view.py`. It reads generated metadata from `data/*.json`, which the server takes from
`.metadata/generated/data/`, and selected documents through the same server’s read-only `/doc/` route.
It makes no external network request, and its page policy allows scripts, styles,
images, fonts and fetches from its own address only.

## Screens

| Group | Screen | Shows |
| --- | --- | --- |
| Workspace | Overview | What needs a person first (a story that is blocked, fails lint or waits on a question; a task marked blocked), then each project's progress bar over its tasks, then totals and the lint gate. |
| | Features | Every feature with its place on the lifecycle; View reads the story. |
| | Feature | Criteria, tasks, records, links, blockers, sign-off state and its own trace map. |
| Plan | Board | A Jira-style board. A summary and a Needs attention panel, then one horizontal lane per group, in work order, with a row per story and five status columns (not started, planned, in progress, blocked, done); each task is a card in the column its plan records. Read-only: nothing is dragged, and a story shows the command that moves it on. |
| | Tasks | Tasks by feature, with what each traces to. |
| Knowledge | Graph | One page: an outline beside the trace map (business objective, group, feature, acceptance criterion, task, optionally code files), with coverage counts and placeholders for missing links; a network view; a table; the outline full width. A project select shows one project at a time, each project in turn, or only the links across projects. |
| Governance | Records | Questions, decisions, change requests, amendments. |
| | Quality | Lint gate, results, findings and drift. |

Status is shown by a shape (circle with check, diamond, triangle, square, hollow circle) and
a word, never by colour alone. `Ctrl/Cmd+K` opens a palette that jumps to a screen or item. Theme, accent and density are kept in the browser (`specwright-*` keys).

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

## Trace map folding

The trace map draws objectives, groups and features by default. A feature's criteria and tasks are
folded into counts on its card (`2 criteria · 3 tasks`, with `▲` and the number of open items:
a criterion no task covers, a task no criterion owns, or no criterion at all). Choosing a feature
opens its own criteria and tasks beside it and lights the chain; choosing it again, or the arrow
on its card, folds it. The arrow keeps a feature open while you look at others. Open all is
offered up to 150 criteria and tasks. Coverage, Find and the outline still reach folded items: a
match inside a folded feature marks that feature, and choosing a criterion or task from the
outline or an address opens its feature. A map with more than 250 objectives, groups and features
shows the chain around one chosen item instead.

## Graph page views

The outline lists projects and groups open and each feature closed, with its criterion and task
counts on the row; a closed branch draws nothing below it. Choosing a feature (here or on the
trace map) opens its own criteria and tasks.

The outline sits beside the Trace and the Network views; the Table and the Outline view are whole
pages, and on a narrow screen the outline gives way to the Outline view. Choosing a feature opens
its own criteria and tasks and closes the ones opened before, in the outline and on the trace map
alike. Items slide, fade and fly out of their feature as they open and fold, and the frame of the
trace map grows and shrinks with them; with reduced motion set, they change with no movement. In the Network view the item under the pointer grows, its neighbours and
links stay lit while the rest fade, and a tip names it. Items close to the pointer step aside a
little, and an item can be dragged; a click still chooses it. With reduced motion set, items do
not move on their own.

## Preview and tables

Pressing View on a table row or board card, or the eye on a graph card or outline row, opens the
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

## The graph page

The select at the top of the page chooses one project, each project in turn, or the links across
projects. A project's graph also shows the groups and objectives of other projects that its features
belong to, dashed and labelled with their project, so a link across projects is drawn instead of
reported as missing. The outline on the left (also the Outline view, and where the old `#/tree`
address goes) selects the same item as the map.

## The trace map

Left to right: business objective, group, feature, acceptance criterion, task. A feature belongs to exactly one group (its folder)
and names the business objectives it serves itself; a group is a label for work order, so it
needs no objective of its own. Choosing an item lights up
everything it connects to, above and below. Only links the data holds are drawn. Where one is
missing, a dashed placeholder says so ("No objective yet", "No task covers this criterion") and names
the skill that fills it, because the console only reads. The strip above the map counts each kind
of gap; choose a measure to point at the items that miss the link. Code files that tasks say they
change are hidden until you switch them on. Jira issue keys come from the identifier registry and
show on mapped items. Tasks remain local unless the user explicitly chooses task publication
through sw-ship; a task key alone never proves current publication or completion.

## Adapting it

The console in `<spec root>/console/` is ordinary source. `view.py dev` runs its dev server
with hot reload against the real data. Local edits are kept: `prepare` refuses to overwrite
them without `--force`. The data contract in `console/contract/` is generated from the
Python format and replaced on every upgrade.
