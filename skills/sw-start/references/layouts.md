# Layouts

Two choices shape a workspace. The **shape** is one project or a program of several (this
file). The **work layout** is how each project breaks its work down: `layered` (epic → story →
tasks → plan) or `compact` (feature → plan). It is chosen per project, switched by script at
any time, and described in `_shared/references/layout.md`.

The spec root is always the `.specwright/` folder of the repository. It holds `project.yaml`
(one project) or `workspace.yaml` (program). All spec paths are relative to it. There is no
standalone spec folder at the repository root; an older one is read so `workspace.py upgrade`
can move it.

| Shape | Manifest | Use when |
| --- | --- | --- |
| project | `.specwright/project.yaml` with `code: "."` | One project in the repository. |
| program | `.specwright/workspace.yaml` + `projects/<SCOPE>/project.yaml` | Several projects share one spec root; each project may set its own `code` folder (e.g. `services/orders`). |

Scope folders under each project, who writes them and what they hold. Nothing outside these
folders is read as evidence; `graph build` and the quality gate report any other top-level folder
(list extras in the manifest `ignore_folders`).

| Folder | Holds | Owner |
| --- | --- | --- |
| `sources/` | `SRC-NNNN--slug.md` snapshots (immutable), `raw/` original bytes, `imports/<batch>/manifest.json` per import batch | sw-craft |
| `analysis/` | `ideas/`, `candidates/` (worker files and `assignment.tsv`), `baseline/` (the legacy register) | sw-craft |
| `epics/` | one folder per epic: `EPIC-NNN/EPIC-NNN--slug.md`. Compact: not created; an epic is an optional group | sw-craft |
| `features/` | one folder per feature: `FEAT-NNN.story.md`, `.card.md`, `.feature`, `review/`, `foundation/`. Compact: also `FEAT-NNN.tasks.md` | sw-craft |
| `tasks/` | layered only. One folder per feature: `FEAT-NNN.tasks.md`, `prompts/` (derived, git-ignored) | sw-craft writes the tasks, sw-forge the prompts |
| `plans/` | one folder per feature holding its implementation plan `FEAT-NNN.plan.md`. Compact: also `prompts/` (derived, git-ignored) | sw-forge |
| `records/` | questions, decisions, change requests, amendments | `record.py`, sw-craft |
| `diagrams/`, `assets/`, `snapshots/` | diagrams, user assets, remote snapshots | their capabilities |
| `.metadata/` | truth, tracked: registry, asset registry, write log, scan decisions, provenance, `READ-FIRST.md`. `generated/` (index, graph, data, RTM, reports) and `run/` (scratch, locks) are git-ignored (`_shared/references/graph-model.md`) | shared scripts |

One folder per item is the address an agent works with. The graph, the console and the ready list
are the way to *find* an item; the folder is what to open once it is named. Layered:

    epics/EPIC-001/EPIC-001--refunds.md
    features/FEAT-001/FEAT-001.story.md
    features/FEAT-001/FEAT-001.card.md
    features/FEAT-001/review/FEAT-001.debate.md
    tasks/FEAT-001/FEAT-001.tasks.md
    tasks/FEAT-001/prompts/TASK-001-1.md
    plans/FEAT-001/FEAT-001.plan.md

Compact (the feature folder is the whole feature, the plan folder is how to build it):

    features/FEAT-001/FEAT-001.story.md
    features/FEAT-001/FEAT-001.tasks.md
    plans/FEAT-001/FEAT-001.plan.md
    plans/FEAT-001/prompts/TASK-001-1.md

Scripts find a tasks file or a prompts folder in either home, so ask `graph.py show <item>`
for the path instead of building it by hand.

Pictures stay in `diagrams/FEAT-001.*`; a story embeds one as `../../diagrams/<file>`.
`workspace.py upgrade` moves a project written with `02-drafts/`, `03-plan/`,
`01-analysis/epics/`, `00-inbox/`, and `01-analysis/` to this layout (dry run first; `--apply`
to move). `00-inbox/` becomes `sources/`. `01-analysis/` becomes `analysis/`, after epics have
moved to `epics/`.

## What git tracks

Authored files and the truth flat in `.metadata/` are tracked. Generated files, run-time
files, folder views, session prompts and the review pack and brief are git-ignored and written
again on demand (`_shared/references/checkpoint.md`). The spec folder is either part of the
code repository (`shared`) or its own local repository that the code repository does not see
(`local`); `scripts/workspace.py repo get|set` shows and switches it.

## Rules

- Workspace setup may initialize Git according to its setup contract. Existing docs-only
  workspaces need no Git for ordinary work or delegation; checkpoint reports no-repo.
  Never initialize Git solely to enable workers or a checkpoint.
- A program manifest wins over nested project files when resolving the root.
- Link projects with qualified IDs such as `REF:EPIC-001`.
- Never write outside `.specwright/` unless asked. `workspace.py init` and `upgrade --apply`
  may append a two-line pointer to an existing repository `AGENTS.md`. They do not create that
  file. The full file comes from the foundation story. The document map is `.specwright/index.md`.
- `assets/` holds user-provided references; only the assets capability writes there.
