# Manifest schema

`project.yaml` (or each `projects/<SCOPE>/project.yaml` under a program `workspace.yaml`)
holds every field later skills resolve.

| Field | Meaning |
| --- | --- |
| `scope` | Project id, 2–5 uppercase letters. |
| `name` | Display name. |
| `code` | Code folder this project owns (relative to the repository). |
| `foundation` | Written by `foundation.py scan --write` and `draft`: `mode` (`new` or `adopt`), `scanned` (the day), and one state per concern (`stack`, `agents`, `design`, `conventions`, `tooling`: `create`, `migrate`, `merge`, `current`, `none`). Never edited by hand. See `_shared/references/foundation.md`, Existing code. |
| `groups` | The work groups in work order: `- {name: refunds, goal: "money back without a call"}`. A group is the folder `work/<name>/`; `foundation` is always first. Added by `record.py accept-split --group` and `workspace.py group add`; reordered with `workspace.py group order`. Free text, grows as features come. See `_shared/references/chain.md`. |
| `tracker` | `kind` (`jira`, `github`, `gitlab`) and its settings: Jira `site`, `project_key`; GitHub `repo`, `project`, `project_owner`, `issue_types`; GitLab `site`, `project`, `status`; plus `status_sync`. `TBD` until the user supplies them (`workspace.py tracker set`; `_shared/references/tracker.md`). |
| `status_map` | Overrides for the feature-to-tracker mapping, keyed by delivery state (`accepted`, `planned`, `in-development`, `done`, `shipped`, `withdrawn`; `_shared/references/status-map.md`). |
| `governance` | `flow`: `auto` (default; stations hand off on their own and stop only for a human decision or a blocker), `guided` (one plain "continue?" per station) or `step`; `depth`: `full` (default) or `light`; `session`: `small`, `medium` (default) or `large`, the files one coding-agent prompt may carry (4, 8, 15); `parallel`: `auto` (default), `on` or `off`, how a run of several items fans out, with no cap on how many run at once (`_shared/references/parallel-writers.md`). `audience`: `fusion` (default) or `agents`, who the spec is presented for (`_shared/references/audience.md`). Change with `workspace.py governance set`. See `_shared/references/governance.md`. |
| `approvers` | `role`, `name`, `account_id` entries. Optional: only for a formal sign-off, and a named decider is checked against them. Add with `workspace.py approvers add`; blank or `TBD` values are refused. |
| `publish` | `transitions` (must stay false); `issue_types` (per level, overrides the tracker's type); `priority_map` (feature `priority` to Jira priority; `_shared/references/tracker.md`). |
| `checkpoint` | `push` (default), `commit` or `off`: how far the end-of-command git checkpoint goes; a program's `workspace.yaml` may set it for every project (`_shared/references/checkpoint.md`). |
| `milestones` | Delivery order: `- {name: mvp, goal: "...", due: 2027-03-01}`. `workspace.py milestone add\|order`. |
| `code_roots` | Read-only code folders the analysis reads: `- {name: shop, path: ../shop}`. Added by sw-craft `analyze.py roots --add`. |
| `output` | `default`: `markdown` (default), `tracker` or `both`; `ask` stays valid but is not the default. A tracker only when configured or the user asks to push. |
| `confluence` | `spaces`: mapped page spaces. |
| `limits` | `child_depth`, `max_pages` for Confluence pulls; `batch_size` (default 50) is the items per sub-batch of a bulk import, which has no total cap. |
| `sources` | Registered import sources: `id`, `system`, `root`, `snapshot_date`, `expected_count` and an optional `legacy_id_pattern` (a regex for the project's old IDs). Add with `workspace.py source add`. |
| `evidence` | `allowed_kinds` a decision may cite: `url`, `ticket`, `document`, `meeting`; add `chat` only when the project accepts it. `url` and `chat` references must be an `https://` permalink (chat outside the current session only). |
| `ignore_folders` | Extra top-level folders the stray-folder report leaves alone. |

Create the manifest once; never overwrite it silently. An unsupplied value stays a
placeholder (`TBD`, empty list) and reads as unknown, never as an authorized default.
