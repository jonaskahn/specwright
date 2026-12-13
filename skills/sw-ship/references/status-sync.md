# Tracker status sync (optional)

Files and git are the record. The tracker (Jira, GitHub or GitLab) mirrors status only when the
project opts in.

## Opt in
Ask the owner once. On yes: `scripts/status_sync.py enable` (sets `tracker.status_sync: true`).
Off again: `status_sync.py enable --off`. Feature publication rules are unchanged; status sync
never edits text and never creates issues.

## Mapping

One mapping from the feature's delivery state to what the tracker shows, per kind:
`_shared/references/tracker.md` (Status) and `_shared/references/status-map.md`. Jira gets a
status; GitHub a Project Status option and open/closed (closed as completed or not planned);
GitLab a `workflow::` label (or native status) and open/closed. Spec and review are not synced.
Manifest `status_map` overrides single entries.

## Run
1. `status_sync.py plan` → keys with `read`: read each with tracker-read and pass
   `--remote KEY=<state>` in the plan's words (`In Progress`, `Todo · open`,
   `workflow::ready · open`), or let `--read` fetch them through `gh` / `glab`.
2. `status_sync.py plan --remote ... | --read` → show the table and the token.
   `drift` rows (the tracker says done or closed, files do not): report; never change local
   files from the tracker.
3. On the owner's yes to that table: `status_sync.py confirm --confirm "<token>"` with the
   same options.
4. `confirmed: true` → one tracker-write per `transitions` row (its `set` says what to set), or
   `status_sync.py apply --confirm "<token>" --read` through `gh` / `glab`. No way to write →
   stop after the plan and say nothing was written.
