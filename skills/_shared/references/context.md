# Shared context

Specwright turns a software idea into implementation-ready work through six public skills
in two roles: sw-craft (BA) and sw-forge (Dev), with sw-start routing, sw-ship publishing,
sw-view showing the state and sw-proof writing manual test cases on request. A feature (BA/PO word) and a feature (Dev/QA word) are the same item, written
FEAT-NNN; never create a FEATURE identifier.

## Skills and owners

| Skill | Role | Owns |
| --- | --- | --- |
| sw-start | — | Detection, routing, workspace setup, the stack lock, the foundation and skeleton decisions, guarded transitions. |
| sw-craft | BA | Source snapshots, assets, candidate facts and conflicts; as-is analysis; the idea brief, INVEST split and FEAT reservation; feature drafts, cards, diagrams, RTM draft columns and the task breakdown; the only recorder of approval (the owner's accept, or a formal sign-off). |
| sw-forge | Dev | The detailed implementation plan, task statuses and evidence, feature verification, and the derived prompts. |
| sw-ship | — | The only writer to the tracker (Jira, GitHub or GitLab), at the level the user chooses. |
| sw-view | — | The local web console over the workspace data. The agent never advances an item there; the person can, through the kit's own scripts. |
| sw-proof | QA | Manual test cases from accepted features, only when called by name. |

Knowledge, trace, lint, status, assets, visuals, data, citations and records are shared
capabilities; they are not stations.

Governance (light or full depth; optional or required sign-off; auto, guided or step flow) is
set in the manifest; `governance.md` is the one table of what each setting allows. Stations hand
off to each other by `handoff.md`.

## Read order

1. The explicitly requested skill’s SKILL.md, or sw-start/SKILL.md for routing; then the files
   its "Read first" line names (kernel.md always; station.md and analysis.md where it says).
2. Route: the output of sw-start's start script and its routing reference.
3. Work: the routed skill's SKILL.md and the references it names.
4. Finish with finish.py and follow handoff.md; completion.md explains repair details.
   (sw-proof finishes with a checkpoint only; sw-view does not finish a station.)
   BA completion never automatically enters the Dev role.

## Terms

Keep IDs stable. Withdrawn IDs remain tombstones; their numbers are never reused. Store
external key mappings in the ID registry. Use qualified IDs (`SCOPE:FEAT-NNN`) across projects.

| Term | Meaning |
| --- | --- |
| Station | Where an item sits: `shape`, `spec`, `review`, `tasks`, `plan`, `publish`, or `inactive` (withdrawn or superseded). |
| Condition | The state inside a station: `not-started`, `in-progress`, `blocked`, `complete` or `unknown`. |
| Chip | A feature's illustration status: `needs illustration`, `no illustration`, `illustrated` or `check illustration`. sw-craft's illustration_check script prints it. |
| Spec root | The folder holding `project.yaml` (flat) or `workspace.yaml` (program). |
| Flat / program | Flat: one project at the spec root. Program: several projects under `projects/<SCOPE>/` that share a workspace. |
| Scope | The short name of one project, for example `REF`. Pass it as `--scope`; a program needs it for every write. |
| Scope root | One project's folder (the spec root when flat, `projects/<SCOPE>/` in a program). Its folders are `inputs/`, `analysis/`, `work/`, `records/`, `.metadata/`, each with an `INDEX.md` board (`sw-start/references/layouts.md`). |
| Active approval | An accept line or formal sign-off whose hash still matches the current feature. A content change makes it stale. |
| Accepted | Stored status `ready-to-publish`, always shown as accepted. The approval then reads `accepted`, `signed-off` or `needs-signoff`. |
| Lead, worker | In a parallel batch the lead is the session agent that guards the writes and saves shared state; a worker is a sub-agent that writes one item's files. |
| Lint gate | `sw_lint.py --root <project> --gate draft\|review\|publish` (in `_shared/scripts` of the skills that lint). Exit 0 clean; 10, 20 or 30 means blocking findings at that gate. |
| DoR | The definition of ready for review: `dor.md`. |
| Business objective | `BO-NNN`. The outcome a feature exists for. A BO has many features; a feature serves one or more BOs, named in its own `bo:`. |
| Visual reference | A mockup, Figma link, screenshot or diagram (asset kinds figma, mockup, image, diagram, or a drawing in `diagrams/`) that shows what to build. The feature lists it in `assets:` and UI/UX; UI tasks cite it in `Visuals:`. |
| Layer | The delivery area of a task, written as a title prefix: backend, frontend, mobile, devops, data, qa, design or docs. One layer per task. |
| TRANSITION token | `TRANSITION <SCOPE>:FEAT-NNN <action> <digest>`, printed by sw-start's transition script preview. The agent passes it for permitted local transitions under the selected flow; the user never types it. A transition is not approval (`lifecycle.md`). |
| PUBLISH token | `PUBLISH <SCOPE>:FEAT-NNN <short-hash>`, printed by sw-ship's `publish.py plan`. |
