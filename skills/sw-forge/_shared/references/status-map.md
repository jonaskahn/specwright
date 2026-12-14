# Status map

Every feature, task and plan has one closed set of states (`kitlib/schema.py`
`STATUSES`). People and skills set the early states; the late states follow the tasks
(`kitlib/progress.py`), so nobody types them and they never disagree with the tasks file.
Each board (`<folder>/INDEX.md`) shows every item's state and how far its work has got
(`in-progress · 2/5 done`). A group has no status of its own: its **round** (features, tasks,
done) is computed from its features (`chain.md`).

| Kind | States | Stored in |
| --- | --- | --- |
| feature | see below | feature front matter |
| task | `not-started` · `planned` · `in-progress` · `done` · `blocked` · `withdrawn` | the task's `Status:` line |
| plan | `draft` · `ready` · `in-progress` · `done` · `superseded` | plan front matter |

## Repository feature statuses

`draft`, `in-review`, `ready-to-publish`, `published`, `ready-for-dev`, `in-development`,
`done`, `superseded`, `withdrawn` (`schema.STATUSES`).

`ready-to-publish` is the stored value; readers see it as **accepted**. The approval reads
`accepted` (the owner's accept), `signed-off` (a formal sign-off) or `needs-signoff` (only an
accept exists while sign-off is required).

## Tracker mapping

One mapping per tracker, used by sw-ship's status sync (and, for Jira snapshots, the lint drift
check L-044). It is keyed by the feature's delivery state, which `progress.delivery_state`
derives from the files; manifest `status_map` overrides single entries. The table shows Jira;
GitHub and GitLab are in `tracker.md` (Status).

| Delivery state | From the files | Jira |
| --- | --- | --- |
| accepted | `ready-to-publish`, `published` or `ready-for-dev`; tasks not ready yet | To Do |
| planned | accepted, and the tasks file is `ready` | Ready for Dev |
| in-development | feature `in-development` | In Progress |
| done | feature `done` | Done |
| shipped | a merged change, or version 1 of a live feature (`origin: as-is`) | Done |
| withdrawn | `withdrawn` or `superseded` | Won't Do |
| spec, review | `draft`, `in-review` | not synced |

## Task statuses

Every task carries `Status:` in its tasks file (`work/<group>/FEAT-NNN/FEAT-NNN.tasks.md`): `not-started` (the default when the
line is absent), `planned` (sw-forge wrote its detailed plan section), `in-progress`, `done`
(with an `Evidence:` line saying how it was proven) or `blocked` (with `Blocked because:`). A
withdrawn task stays as a `~~TASK-001-3~~` tombstone. Set it with `forge.py status`. A word
written by hand still reads right when it plainly means one: `In progress`, `building`, `WIP`
read as `in-progress`. Any other word reads as `not-started`, and lint names it (L-082).

A plan may be partial: planned tasks have a section, the remaining tasks stay `not-started`
and are planned just-in-time after the earlier wave. The board shows such a feature at
`plan/in-progress`, not `complete` or `blocked`.

sw-forge is the only writer of these lines (`forge.py status` and `forge.py plan` in its own
scripts folder; `--cr CR-NNN` for the tasks of a nested change request).

## What follows the tasks

After each `forge.py status` or `forge.py plan`, the plans and the feature are recomputed. Only the front matter `status:` line changes.

- Plan (each plan file, over the tasks it covers; `covers:`): `draft` → `ready` once every
  covered task is `planned` (or further) and the plan passes its check. From `ready`: any task started (`in-progress`, `done`, `blocked`) →
  `in-progress`; every task `done` → `done`; nothing started → `ready`.
- Feature (from an accepted state): any task started → `in-development`; every task `done`
  (and, for a plan with a `## Verify` section, the gate recorded by `forge.py verify`)
  with `Evidence:` and every criterion covered → `done`. A reopened task moves `done` back to
  `in-development`. A feature does not fall back from `in-development` by itself, because the
  accepted state it came from is not stored.

A `draft`, `in-review`, `superseded` or `withdrawn` item never moves by itself.

## Who sets each status

| Status | Set by |
| --- | --- |
| `draft` | sw-craft when it creates the feature; sw-start's `return-spec` transition |
| `in-review` | sw-start's `submit-review` transition, after a passing review lint gate |
| `ready-to-publish` (accepted) | sw-craft only |
| `published` | No skill writes it now. sw-ship records a publish in the registry (`State: published`) and leaves the feature status as it is |
| `ready-for-dev` | No skill writes it. It is recognised when a feature already carries it (for example mirrored from Jira) and is treated like accepted for planning |
| `in-development`, `done` | sw-forge (`forge.py status`), from the tasks |
| plan `ready`, `in-progress`, `done` | follow the tasks (`forge.py plan`, `forge.py status`) |
| `superseded`, `withdrawn` | An authorized withdrawal or replacement; the ID stays as a tombstone |

## Ownership

The mapping is the built-in table per tracker (`kitlib/tracker.py`) plus the project's
overrides in the manifest `status_map`. sw-ship checks drift against it; the lint
capability checks status validity; only sw-craft moves a draft to `ready-to-publish`. A
status change never implies approval; approval is a hash-bound accept or named evidence
(`governance.md`).
