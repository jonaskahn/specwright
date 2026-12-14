# Dry-run format

`scripts/publish.py plan` prints the per-level dry-run: what the files would write to the
tracker. Show it to the user before any confirmation. The files are the source of truth and the
tracker mirrors them (`_shared/references/tracker.md`).

## Result fields

| Field | Meaning |
| --- | --- |
| `scope_id` | Resolved qualified feature id (`SCOPE:FEAT-NNN`). |
| `jira_key` | Target key, or `NEW` for a create (feature text plan). |
| `project` | Tracker place from the manifest. |
| `draft_hash` | Full draft content hash. |
| `plan_hash`, `short_hash` | Bind the whole plan (sections, fields, links, attachments, calls), not just the draft. |
| `updated` | Remote update timestamp the edit is checked against. |
| `sections` | One row per feature section: `base`, `current`, `new`, `action`. |

## Section actions

| Action | Meaning |
| --- | --- |
| `no-op` | Draft and remote agree; nothing to change. |
| `apply` | The draft changes the section safely; a diff is shown. |
| `drift` | The remote section changed since the last publish. Show it and stop: it is reported, never pulled back. |

## Plan classification

The plan result carries `exit_code`, derived from the actions: `0` no write, `1` apply, `3`
drift (`drift` present). Drift blocks the write until the person decides: change the files
through a change request so they say what the tracker should say, or publish the files over the
remote edit with a new yes.

This classification is separate from the process exit of scripts/publish.py: `0` the
preconditions pass and the plan is printed; `2` blocked plan or usage error.

## Per-level plan (`--level feature|task`)

One line per item: `ID → create|update [KEY] (Type [of PARENT])`. The header names the tracker
and its place (`to github acme/shop`). GitHub and GitLab rows add `labels:` and the body hash;
the token `PUBLISH <SCOPE>:FEAT-NNN <hash>` binds the table, every body and the feature's draft
hash, so any edit after the yes needs a new dry-run. A task level is blocked until its feature
has a tracker key (`_shared/references/tracker.md`).
