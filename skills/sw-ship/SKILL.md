---
name: sw-ship
description: Publishes accepted features and tasks to the project's tracker (Jira, GitHub or GitLab issues); groups, milestones and tags become labels. Use only when explicitly asked to ship, publish, push to Jira, GitHub or GitLab, or sync tracker status. Requires a scope choice, a dry-run and fresh confirmation of the exact plan; records remote calls locally. Never starts automatically. Do NOT use for drafting, analysis or approval (use sw-craft), implementation plans (use sw-forge), or bulk tracker edits.
---

# sw-ship

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

Publish to the project's tracker (Jira, GitHub or GitLab) behind a scope question, a dry-run
and a fresh yes to that exact plan. Optional: no other skill runs it, and nothing is published
unless the user asks now. A project in the `agents` audience publishes nothing
(`_shared/references/audience.md`). How items land and look on each tracker:
`_shared/references/tracker.md`.

Read first, once per session: `_shared/references/kernel.md`, `_shared/references/station.md`. Artifacts follow `_shared/references/agent-style.md`.
Every other file only when a step or a table below names it.

## Writes

The tracker, through a session tool (`tracker-write`) or, for GitHub and GitLab, the `gh` or
`glab` CLI run by `scripts/tracker_apply.py` and `scripts/status_sync.py`; then the registry
`Tracker key` and `State`, the RTM Tracker column and the write log
(`references/field-ownership.md`).

## Steps

Recap before you open a file (kernel.md, Data).

Status first and last (kernel.md): the first command on each item is `_shared/scripts/agents.py working <ITEM>... --skill sw-ship --doing "<a few words>"`; the last is Finish, with `--item` for each item.

1. **Detect.** `../sw-start/scripts/workspace.py tracker get` names the tracker. Say once which session tool or
   CLI will write (Jira, GitHub or GitLab MCP server; `gh`; `glab`). None, or no tracker set →
   deliver Markdown and offer setup (`../sw-start/scripts/workspace.py tracker set --kind ...`). A stored
   preference is never permission.
2. **Scope.** Require an explicit publish request and items accepted or later
   (`references/publish-protocol.md`) with a current approval;
   then ask one question: feature only · tasks only · feature + tasks · nothing. No default
   level: wait for the answer; never assume every level.
   Tasks need the feature published first. No parent item sits above a feature: its group,
   milestone and tags travel as labels (`group:<name>`, `milestone:<name>`, `area:billing` for
   a `key:value` tag, `tag:<word>` for a plain one).
   **Published items stay.** An update changes title, body, labels and blocking links only;
   it never moves, re-parents, renames or closes an item. A feature moved to another group or
   milestone gets the new label on the next update; the old label stays. A feature changed in
   place after publish (`record.py change`, sw-craft) is updated here only on a new publish
   request.
3. **Plan.** `scripts/publish.py plan --root <project> --feat FEAT-NNN --scope <S> --level feature|task` → a
   dry-run table per level: `FEAT-004 → update acme/shop#45 (Feature)`,
   `TASK-004-1 → create (Sub-task of PROJ-123)`; every row adds labels and a body hash. Exit 2 = blocked. Before showing it, read each listed item that
   has a key with the tracker's read tool. If it changed since the last publish, show the
   change and stop (`references/publish-protocol.md`).
4. **Confirm.** Show the full plan and `PUBLISH <S>:FEAT-NNN <hash>`. On the user's fresh yes to
   that exact plan: `scripts/publish.py confirm --root <project> --feat FEAT-NNN --scope <S>
   --level <same level> --confirm <token>`; false → stop. A remembered yes is never approval.
5. **Apply.** One operation at a time, bound to the plan hash. No deletes, no forced
   transitions. Never retry an ambiguous create; check the remote state first.
   - Session tool: `scripts/tracker_apply.py ops ... --confirm <token>` lists the operations
     (title, Markdown body with its marker, labels, parent, priority) and logs an INTENT for
     each under the printed `run`; Jira bodies go through the Jira tool's own conversion.
   - `gh` / `glab`: `scripts/tracker_apply.py apply ... --confirm <token>` runs them, logs each
     call and records the keys.
6. **Record locally.** After a session tool: `scripts/tracker_apply.py record ... --confirm
   <token> --run <run> --key ITEM=KEY ...` logs the RESULT of each operation with a key, then
   writes the registry `Tracker key`, `Last published draft hash`, `State` and the RTM Tracker
   column. An operation with no key keeps its open INTENT. Drift is reported, never pulled.

Status sync (optional, opt-in): `references/status-sync.md`, at the feature level.

## Stop when

Failed precondition, remote drift since the last publish (read before the write), identity ambiguity (a marker or label names another item),
ambiguous create, no write tool or CLI, no fresh yes, a task level before its feature is published.

## Finish

Run `_shared/scripts/finish.py --skill sw-ship --subject "<FEAT-NNN> publish record" --item FEAT-NNN --cwd <project>`
and act on its `handoff.mode` (`_shared/references/handoff.md`).
On `done`: report what was created or updated per level and what stayed local.

## Load only when

| Need | File |
| --- | --- |
| Dry-run levels, exit codes | references/dry-run-format.md |
| Owned fields, local updates, issue types | references/field-ownership.md |
| Publish protocol, the remote read before a write | references/publish-protocol.md |
| Tool capabilities | references/capabilities.md |
| Trackers: how items land, keys, labels, status, ways to write | _shared/references/tracker.md |
| Status-only sync of shipped and planned items | references/status-sync.md; scripts/status_sync.py --help |
| A step above is unclear or a script errors | references/procedure.md |
