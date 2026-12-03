# Trackers: Jira, GitHub, GitLab

Each project tracks its work in one tracker, set in its `project.yaml` (`kitlib/tracker.py`):

    workspace.py tracker set --kind jira   --site https://acme.atlassian.net --project-key SHOP
    workspace.py tracker set --kind github --repo acme/shop [--project 7] [--project-owner acme]
    workspace.py tracker set --kind gitlab --project acme/shop [--group acme --epics work-item]
                                           [--status native]

A program can mix trackers: each project uses its own, and a cross-project epic lives in the
tracker of its home project. Setting a tracker configures sw-ship; it never permits a write.

## The rules do not change with the tracker

- The files are the source of truth. A tracker only receives what a confirmed plan pushes.
- Every write needs a dry-run, the `PUBLISH …` or `SYNC …` line, and a fresh yes to that exact
  plan. A stored yes never counts.
- Changes made in the tracker are reported as drift, never pulled back.
- Never delete, never force a status, never retry a create whose result is unknown.

## How items land

| Ours | Jira | GitHub | GitLab |
| --- | --- | --- | --- |
| Epic | Epic | Issue of type Epic (an organization's issue types); with `--issue-types false`, a plain issue labelled `type:epic` | Epic work item in `--group` (`--epics work-item`, Premium and up); by default an issue labelled `type::epic` |
| Story | Story under the epic | Issue of type Feature, sub-issue of the epic | Issue, child of the epic (linked as related when the epic is a labelled issue) |
| Task | Sub-task | Issue of type Task, sub-issue of the story | Task work item, child of the issue |
| Body | Markdown converted by the Jira tool | Markdown as written | Markdown as written |
| Key | `SHOP-123` | `acme/shop#45` | `acme/shop#12`, an epic `acme&5` |

Labels on every item: `specwright`, `proj:<SCOPE>`, and `feat:FEAT-NNN` below the epic. Labels
are only added, never removed. GitHub and GitLab have no entity property, so the body ends with
a hidden marker, `<!-- specwright:REF:FEAT-001 -->`, which finds the item again when the
registry has no key. A plan creates nothing whose marker already exists: it stops and asks to
record the existing key. Tasks need their story's key first: publish the story level before
the task level.

Image files are not uploaded to GitHub (it has no upload API): diagrams stay as Mermaid, which
GitHub and GitLab draw, and images stay as links.

## Work layouts

Publishing follows the project's work layout (`_shared/references/layout.md`). The tracker,
the keys and the rules above are the same in both.

| | `layered` | `compact` |
| --- | --- | --- |
| Epic level | the story's epic | offered only when the feature has an epic (an optional group) |
| A new story | created under its epic, when the epic has a key | created at the top level of the tracker |
| A new task | created under its story | created under its story |
| Tasks read from | `tasks/FEAT-NNN/` | `features/FEAT-NNN/` |

`publish.py levels` (sw-ship) lists the levels one feature can publish now.

**A switch of layout changes nothing in the tracker.** The registry keeps every `Tracker key`,
`State` and published hash; no issue is moved, re-parented, relabelled, closed or deleted. An
update of a published item writes its title, body, labels and blocking links and leaves its
parent alone, so a story published at the top level stays there after its project turns
layered, and a story published under an epic stays there after its project turns compact.
Only items created after the switch are filed the new way. To group already published stories
under a new epic in the tracker, do it in the tracker; it is reported as drift, never undone.

## Dependencies are blocking links

`depends_on` / `Depends on` means "must be complete first", so it is published as a blocking
link, never a "relates to" link. Each row of the plan lists `blocked by:` keys.

| Tracker | How |
| --- | --- |
| Jira | an "is blocked by" issue link (the operation's `blocked_by`, through the Jira tool) |
| GitHub | an issue dependency: "blocked by" (`POST …/issues/{n}/dependencies/blocked_by`) |
| GitLab | an `is_blocked_by` issue link with `--blocking-links true` (a paid tier); always also a "Blocked by:" line in the body, the only record on Free |

Every GitHub and GitLab body also ends with "Blocked by: …" above the marker, so the meaning is
readable on every tier. A dependency that is not published yet has no key: the dry-run says so,
and the link is added on a later update. Existing links are never removed.

## Status

The story's delivery state (`progress.delivery_state`, `status-map.md`) decides what the
tracker shows; manifest `status_map` overrides single entries.

| Delivery state | Jira | GitHub (Project linked) | GitLab labels (default) | GitLab native |
| --- | --- | --- | --- | --- |
| accepted | To Do | Todo · open | `workflow::todo` · open | To do |
| planned | Ready for Dev | Todo · open | `workflow::ready` · open | To do |
| in-development | In Progress | In Progress · open | `workflow::in-progress` · open | In progress |
| done, shipped | Done | Done · closed (completed) | `workflow::done` · closed | Done · closed |
| withdrawn | Won't Do | closed (not planned) | `workflow::wont-do` · closed | Won't do · closed |

Without a linked Project, GitHub shows only open or closed. GitLab labels replace each other
only on paid tiers, so the sync removes the old `workflow::` label itself.

## How the agent writes

Two ways, chosen by what the session has; both run the same confirmed operations.

| Way | Publish | Status |
| --- | --- | --- |
| A session tool: the Jira, GitHub or GitLab MCP server (`tracker-write`) | `tracker_apply.py ops` prints the operations; run them one by one, then `tracker_apply.py record --key ITEM=KEY` | run each row of the confirmed `SYNC` plan |
| The official CLI, `gh` or `glab`, installed and logged in (GitHub and GitLab only) | `tracker_apply.py apply` runs and records them | `status_sync.py apply` |

GitHub MCP: create or update the issue (with `type`), add it as a sub-issue of its parent, set
the Project field (projects toolset). GitLab MCP: `save_work_item` with `parent_id`, `labels`,
`status_id` and `state`. Native GitLab status needs the MCP server; with `glab`, use labels.

The CLI path writes the same INTENT and RESULT lines to `.metadata/write-log.md` as Jira does.
It uses the CLI's own login: never read, print or store a token.
