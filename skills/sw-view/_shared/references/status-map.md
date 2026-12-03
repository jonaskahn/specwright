# Status map

Every epic, story, task and plan has one closed set of states (`kitlib/schema.py`
`STATUSES`). People and skills set the early states; the late states follow the tasks
(`kitlib/progress.py`), so nobody types them and they never disagree with the tasks file.
Each folder view (`<folder>/index.md`) shows the set at the top and every item's state, with
how far its work has got (`in-progress · 2/5 done`).

| Kind | States | Stored in |
| --- | --- | --- |
| epic | `draft` · `approved` · `in-progress` · `done` · `superseded` · `withdrawn` | epic front matter |
| story | see below | story front matter |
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
check L-044). It is keyed by the story's delivery state, which `progress.delivery_state`
derives from the files; manifest `status_map` overrides single entries. The table shows Jira;
GitHub and GitLab are in `tracker.md` (Status).

| Delivery state | From the files | Jira |
| --- | --- | --- |
| accepted | `ready-to-publish`, `published` or `ready-for-dev`; tasks not ready yet | To Do |
| planned | accepted, and the tasks file is `ready` | Ready for Dev |
| in-development | story `in-development` | In Progress |
| done | story `done` | Done |
| shipped | a merged change, or version 1 of a live feature (`origin: as-is`) | Done |
| withdrawn | `withdrawn` or `superseded` | Won't Do |
| spec, review | `draft`, `in-review` | not synced |

## Task statuses

Every task carries `Status:` in its tasks file (`tasks/FEAT-NNN/FEAT-NNN.tasks.md`, or `features/FEAT-NNN/FEAT-NNN.tasks.md` in the compact layout): `not-started` (the default when the
line is absent), `planned` (sw-forge wrote its detailed plan section), `in-progress`, `done`
(with an `Evidence:` line saying how it was proven) or `blocked` (with `Blocked because:`). A
withdrawn task stays as a `~~TASK-001-3~~` tombstone.

A plan may be partial: planned tasks have a section, the remaining tasks stay `not-started`
and are planned just-in-time after the earlier wave. The board shows such a feature at
`plan/in-progress`, not `complete` or `blocked`.

sw-forge is the only writer of these lines (`forge.py status` and `forge.py plan` in its own
scripts folder).

## What follows the tasks

After each `forge.py status` or `forge.py plan`, the plan, the story and every epic the story
names are recomputed. Only the front matter `status:` line changes.

- Plan: `draft` → `ready` once every active task is `planned` (or further) and the plan
  passes its check. From `ready`: any task started (`in-progress`, `done`, `blocked`) →
  `in-progress`; every task `done` → `done`; nothing started → `ready`.
- Story (from an accepted state): any task started → `in-development`; every task `done`
  with `Evidence:` and every criterion covered → `done`. A reopened task moves `done` back to
  `in-development`. A story does not fall back from `in-development` by itself, because the
  accepted state it came from is not stored.
- Epic (from `approved`): a member story `in-development` or `done` → `in-progress`; every
  active member `done` → `done`. Members are the stories, in any project of the workspace,
  whose `epic:` names it.

A `draft`, `in-review`, `superseded` or `withdrawn` item never moves by itself.

## Who sets each status

| Status | Set by |
| --- | --- |
| `draft` | sw-craft when it creates the story; sw-start's `return-spec` transition |
| `in-review` | sw-start's `submit-review` transition, after a passing review lint gate |
| `ready-to-publish` (accepted) | sw-craft only |
| `published` | sw-ship, after every remote operation succeeded |
| `ready-for-dev` | No skill writes it. It is recognised when a story already carries it (for example mirrored from Jira) and is treated like accepted for planning |
| `in-development`, `done` | sw-forge (`forge.py status`), from the tasks |
| epic `draft` | sw-craft when it creates the epic |
| epic `approved` | `chain.py confirm EPIC-NNN` (sw-craft's epics layer): confirming is approving |
| epic `in-progress`, `done` | follow its stories |
| plan `ready`, `in-progress`, `done` | follow the tasks (`forge.py plan`, `forge.py status`) |
| `superseded`, `withdrawn` | An authorized withdrawal or replacement; the ID stays as a tombstone |

## Ownership

The manifest `status_map` is the mapping. sw-ship checks drift against it; the lint
capability checks status validity; only sw-craft moves a draft to `ready-to-publish`. A
status change never implies approval; approval is a hash-bound accept or named evidence
(`governance.md`).
