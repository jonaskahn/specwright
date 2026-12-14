# Trackers: Jira, GitHub, GitLab

Each project tracks its work in one tracker, set in its `project.yaml` (`kitlib/tracker.py`):

    workspace.py tracker set --kind jira   --site https://acme.atlassian.net --project-key SHOP
    workspace.py tracker set --kind github --repo acme/shop [--project 7] [--project-owner acme]
    workspace.py tracker set --kind gitlab --project acme/shop [--status native]

A program can mix trackers: each project uses its own. Setting a tracker configures sw-ship; it never permits a write.

## The rules do not change with the tracker

- The files are the source of truth. A tracker only receives what a confirmed plan pushes.
- Every write needs a dry-run, the `PUBLISH …` or `SYNC …` line, and a fresh yes to that exact
  plan. A stored yes never counts.
- Changes made in the tracker are reported as drift, never pulled back.
- Never delete, never force a status, never retry a create whose result is unknown.

## How items land

| Ours | Jira | GitHub | GitLab |
| --- | --- | --- | --- |
| Feature | Story | Issue of type Feature | Issue |
| Task | Sub-task | Issue of type Task, sub-issue of the feature | Task work item, child of the issue |
| Body | Markdown converted by the Jira tool | Markdown as written | Markdown as written |
| Key | `SHOP-123` | `acme/shop#45` | `acme/shop#12` |

Labels on every item: `specwright`, `proj:<SCOPE>`, `feat:FEAT-NNN`, `group:<name>`,
`milestone:<name>` and one label per feature tag: a plain tag as `tag:<word>`, a `key:value`
tag as itself (`area:billing`). There is no item above a feature: the group and the milestone
are labels. Labels are only added, never removed. GitHub and GitLab have no entity property,
so the body ends with a hidden marker, `<!-- specwright:REF:FEAT-001 -->`, which finds the
item again when the registry has no key. A plan creates nothing whose marker already exists:
it stops and asks to record the existing key. Tasks need their feature's key first: publish
the feature level before the task level.

Image files are not uploaded to GitHub (it has no upload API): diagrams stay as Mermaid, which
GitHub and GitLab draw, and images stay as links.

## Levels

`publish.py levels` (sw-ship) lists the levels one feature can publish now: the feature, then
its tasks (under the feature, once the feature has a key).

An update of a published item writes its title, body, labels and blocking links and leaves its
parent alone. No issue is moved, re-parented, closed or deleted. A feature moved to another
group or milestone gets the new `group:` or `milestone:` label on its next update; the old label
stays, because labels are only added.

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

The feature's delivery state (`progress.delivery_state`, `status-map.md`) decides what the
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
