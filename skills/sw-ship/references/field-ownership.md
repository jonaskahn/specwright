# Field ownership

Convert only fields this skill owns; preserve everything else byte for byte.

## Owned fields

`tracker_apply.py ops` (session tool) and `apply` (`gh`, `glab`) send the same fields to every
tracker.

| Field | Source |
| --- | --- |
| `title` (Jira `summary`) | Feature `title`; a task as `TASK-NNN-N <title>`. At most 250 characters. |
| `body` (Jira `description`) | Feature Markdown without its tasks, or the task block; then a `Blocked by:` line and the hidden marker. The Jira tool converts the Markdown. |
| `labels` | Added, never replaced: `specwright`, `proj:<scope>`, `feat:<id>`, `group:<name>`, `milestone:<name>`, one per feature tag (`_shared/references/tracker.md`). |
| `parent` | A task's create only: the feature's Tracker key. A feature has no parent; an update never re-parents. |
| `type` | From the level (Story, Sub-task on Jira), overridable in `publish.issue_types`. |
| `priority` | Jira feature only: from feature `priority` (`must` High, `should` Medium, `could` Low), overridable in `publish.priority_map`. |
| `blocked_by` | Blocking links to published dependencies (`_shared/references/tracker.md`). |

These are derived at publish and are not feature keys. Foreign fields, labels and links stay
untouched. Do not store `jira_summary`, `jira_parent`, `jira_issuetype` or `jira_priority` on the feature.

## Local index writes

After every remote write succeeds, update exactly:

- registry columns `Tracker key`, `Last published draft hash` and `State` (`published`) for each published item;
- RTM column `Tracker [sw-ship]` for the feature.

`tracker_apply.py record` (or `apply`) writes both. Nothing else changes: the feature's `status`,
its card and the RTM `Drift` column stay as they are.

Column ownership is enforced in `_shared/scripts/kitlib/rtm.py` (rules:
`_shared/references/rtm-contract.md`). sw-ship may not set the BO, BR/NFR or Feature
draft columns; those belong to sw-craft.
