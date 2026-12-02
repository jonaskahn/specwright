# Status map

Every epic, story, task and plan has one closed set of states (`kitlib/schema.py`
`STATUSES`). People and skills set the early states; the late states follow the tasks
(`kitlib/progress.py`), so nobody types them and they never disagree with the tasks file.
Each folder view (`<folder>/index.md`) shows the set at the top and every item's state, with
how far its work has got (`in-progress · 2/5 done`).

| Kind | States | Stored in |
| --- | --- | --- |
| epic | `draft` · `approved` · `in-progress` · `done` · `superseded` · `withdrawn` | epic front matter |
| story | `draft` · `in-review` · `ready-to-publish` · `published` · `ready-for-dev` · `in-development` · `done` · `superseded` · `withdrawn` | story front matter |
| tasks file | `draft` · `ready` | tasks front matter |
| task | `not-started` · `in-progress` · `done` · `blocked` · `withdrawn` | the task's `Status:` line |
| plan | `draft` · `ready` · `in-progress` · `done` · `superseded` | plan front matter |

`ready-to-publish` is the stored value; readers see it as **accepted**. The approval reads
`accepted` (the owner's accept), `signed-off` (a formal sign-off) or `needs-signoff` (only an
accept exists while sign-off is required).

## Who sets each status

| Status | Set by |
| --- | --- |
| story `draft` | sw-spec when it creates the story; sw-start's `return-spec` transition |
| story `in-review` | sw-start's `submit-review` transition, after a passing review lint gate |
| story `ready-to-publish` (accepted) | sw-review only |
| story `published` | sw-publish, after every remote operation succeeded |
| story `ready-for-dev` | No skill writes it. It is recognised when a story already carries it (for example mirrored from Jira) and is treated like accepted for planning |
| story `in-development`, `done` | follow the tasks (below) |
| epic `draft`, `approved` | sw-shape, with the product owner |
| epic `in-progress`, `done` | follow its stories (below) |
| tasks file `ready` | `check_tasks.py --mark-ready` (coverage only, not approval) |
| plan `ready` | `check_tasks.py --mark-ready`, when the plan passes with the tasks |
| plan `in-progress`, `done` | follow the tasks (below) |
| task state | `task_status.py set TASK-… <state>`: `done` needs `--evidence`, `blocked` needs `--reason` |
| `superseded`, `withdrawn` | An authorized withdrawal or replacement; the ID stays as a tombstone |

## What follows the tasks

After each `task_status.py set`, the plan, the story and every epic the story names are
recomputed. Only the front matter `status:` line changes.

- Plan (from `ready`): any task started (`in-progress`, `done`, `blocked`) → `in-progress`;
  every task `done` → `done`; nothing started → `ready`.
- Story (from an accepted state): any task started → `in-development`; every task `done`
  with `Evidence:` and every criterion covered → `done`. A reopened task moves `done` back to
  `in-development`. A story does not fall back from `in-development` by itself, because the
  accepted state it came from is not stored.
- Epic (from `approved`): a member story `in-development` or `done` → `in-progress`; every
  active member `done` → `done`. Members are the stories, in any project of the workspace,
  whose `epic:` names it.

A `draft`, `in-review`, `superseded` or `withdrawn` item never moves by itself.

## Default Jira mapping

| Status | Jira |
| --- | --- |
| published | To Do |
| ready-for-dev | Ready for Dev |
| in-development | In Progress |
| superseded | Won't Do |
| withdrawn | Won't Do |

## Ownership

The manifest `status_map` is the mapping. sw-publish checks drift against it; the lint
capability checks status validity; only sw-review moves a draft to `ready-to-publish`. A
status change never implies approval; approval is a hash-bound accept or named evidence
(`governance.md`).
