# Shared context

Specwright turns a software idea into implementation-ready work through eleven public skills.
A story (BA/PO word) and a feature (Dev/QA word) are the same item, written FEAT-NNN; never
create a STORY identifier.

## Skills and owners

| Skill | Owns |
| --- | --- |
| sw-start | Detection, routing, workspace setup, guarded transitions, completion maintenance. |
| sw-ingest | Source snapshots, assets, candidate facts, conflicts. |
| sw-analyze | The gap table of an existing system or feature (what it should do vs what it does). |
| sw-discover | The conversation that makes an idea clear, and the brief the owner agrees. |
| sw-shape | The feature split of an agreed idea, and FEAT reservation. |
| sw-spec | Story drafts, cards, BR/BO cards, RTM draft columns. |
| sw-draw | Pictures: the illustration check, diagram rendering and embedding. |
| sw-review | The only recorder of approval: the owner's accept, or a formal sign-off. |
| sw-plan | Implementation plan, tasks and session-sized prompts. |
| sw-publish | The only writer to Jira or Confluence. |
| sw-view | A read-only local web console over the workspace data; never advances an item. |

Knowledge, trace, lint, status, assets, data, citations and records are shared capabilities;
they are not stations.

Governance (sign-off optional or required; flow auto, guided or step; depth light or full;
session size) is set in the manifest; `governance.md` is the one table of what each setting
allows. Stations hand off to each other by `handoff.md`.

## Read order

1. sw-start/SKILL.md and `kernel.md`.
2. Route: the output of sw-start's start script and its routing reference.
3. Work: the routed skill's SKILL.md and the references it names.
4. Finish: `_shared/scripts/finish.py --skill <skill>` and act on `handoff.mode` (`handoff.md`).

## Terms

Keep IDs stable. Withdrawn IDs remain tombstones; their numbers are never reused. Store
external key mappings in the ID registry. Use qualified IDs (`SCOPE:FEAT-NNN`) across projects.

| Term | Meaning |
| --- | --- |
| Station | Where an item sits: `shape`, `spec`, `review`, `plan`, `publish`, or `inactive` (withdrawn or superseded). An idea is discovered before it has a station. |
| Condition | The state inside a station: `not-started`, `in-progress`, `blocked`, `complete` or `unknown`. |
| Chip | A feature's illustration status: `needs illustration`, `no illustration`, `illustrated` or `check illustration`. sw-draw's illustration_check script prints it. |
| Spec root | The folder holding `project.yaml` (flat) or `workspace.yaml` (program). |
| Flat / program | Flat: one project at the spec root. Program: several projects under `projects/<SCOPE>/` that share a workspace. |
| Scope | The short name of one project, for example `REF`. Pass it as `--scope`; a program needs it for every write. |
| Scope root | One project's folder (the spec root when flat, `projects/<SCOPE>/` in a program). Its folders are `00-inbox/`, `01-analysis/`, `02-drafts/`, `03-plan/`, `records/`, `_meta/`. |
| Active approval | An accept line or formal sign-off whose hash still matches the current story. A content change makes it stale. |
| Accepted | Stored status `ready-to-publish`, always shown as accepted. The approval then reads `accepted`, `signed-off` or `needs-signoff`. |
| Lead, worker | In a parallel batch the lead is the session agent that guards the writes and saves shared state; a worker is a sub-agent that writes one item's files. |
| Lint gate | `sw_lint.py --cwd <project> --gate draft\|review\|publish` (in `_shared/scripts` of the skills that lint). Exit 0 clean; 10, 20 or 30 means blocking findings at that gate. |
| DoR | The definition of ready for review: `dor.md`. |
| Business objective | `BO-NNN`. The outcome a feature exists for. A BO has many epics and features; an epic serves one or more BOs (`bo:` on the epic); a feature serves one or more BOs, directly in its own `bo:` or through its epic. Needed to publish (L-005); created with `record.py bo new`. |
| Visual reference | A mockup, Figma link, screenshot or diagram (asset kinds figma, mockup, image, diagram, or a drawing in `diagrams/`) that shows what to build. The story lists it in `assets:` and UI/UX; UI tasks cite it in `Visuals:`. |
| Layer | The delivery area of a task, written as a title prefix: backend, frontend, mobile, devops, data, qa, design or docs. One layer per task. |
| TRANSITION token | `TRANSITION <SCOPE>:FEAT-NNN <action> <digest>`, printed by sw-start's transition script preview. After the user's plain yes the agent passes it; the user never types it. |
| PUBLISH token | `PUBLISH <SCOPE>:FEAT-NNN <short-hash>`, printed by sw-publish's `publish.py plan`. |
