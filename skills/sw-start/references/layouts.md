# Layouts

The **shape** of a workspace (`workspace.py detect`: `flat` or `program`) is one project or a
program of several. Every project has the
same folders, and they follow the work: what came in, what was understood, what is being
built, what was decided. There is one work model, feature → tasks → plans, worked one group at
a time (`_shared/references/chain.md`).

The spec root is always the repository's `.specwright/` folder. It holds `project.yaml` (one
project) or `workspace.yaml` (program). All spec paths are relative to it.

| Shape | Manifest | Use when |
| --- | --- | --- |
| flat | `.specwright/project.yaml` with `code: "."` | One project in the repository. |
| program | `.specwright/workspace.yaml` + `projects/<SCOPE>/project.yaml` | Several projects share one spec root; each project may set its own `code` folder (e.g. `services/orders`). `workspace.py program --apply` turns a one-project workspace into a program, IDs unchanged; features of two projects link with `depends_on` or `needs_contract` (`_shared/references/projects.md`). |

## One project

    .specwright/
    ├─ INDEX.md          root board: the four stages in order, the groups, what to do next (`fusion`)
    ├─ GUIDE.md          how to read this folder; in `agents` a folder below comes with its first file
    ├─ project.yaml      name, governance, groups in work order
    ├─ stack.yaml        the locked stack
    ├─ inputs/           stage 1 · what came in (never edited)
    │  ├─ sources/       SRC-NNNN--slug.md snapshots, raw/ original bytes, imports/<batch>/
    │  ├─ assets/        mockups, images, links the user gave
    │  └─ snapshots/     remote snapshots (jira/, confluence/)
    ├─ analysis/         stage 2 · what we understood
    │  ├─ ideas/         IDEA-<slug>.md briefs
    │  ├─ baseline/      the legacy register, as-is analyses
    │  ├─ candidates/    worker files, assignment.tsv
    │  └─ diagrams/      pictures that belong to no single feature
    ├─ design/           the project design set: DESIGN.md, its library, system/
    ├─ work/             stage 3 · what we build
    │  ├─ foundation/
    │  │  └─ FEAT-000/  the foundation; foundation/ holds its documents (README, design system, ...)
    │  └─ <group>/
    │     └─ FEAT-001/
    │        ├─ FEAT-001.feature.md   its tasks in its ## Tasks section
    │        ├─ plans/      FEAT-001.plan.md, FEAT-001--session-N.plan.md, or one file per task or task group; prompts/SESSION-N.md (derived)
    │        ├─ review/     debate, pack, brief
    │        ├─ design/     the design handoff: answers, handoff, the drawn design
    │        ├─ changes/    CR-NNN/: a nested change to this touched feature (delta criteria, delta tasks, its plan)
    │        └─ diagrams/   this feature's pictures; the feature embeds `diagrams/<file>`
    ├─ records/          stage 4 · what was decided
    │  ├─ questions/     Q-NNN.md
    │  ├─ decisions/     DEC-NNN.md
    │  ├─ concerns/      TC-NNN.md
    │  └─ changes/       CR-NNN.md, amendments
    └─ .metadata/        machine truth; no board (`_shared/references/graph-model.md`)

Nothing outside these folders is read as evidence; `graph build` and the quality gate report
any other top-level folder (list extras in the manifest `ignore_folders`).

| Folder | Owner |
| --- | --- |
| `inputs/` | sw-craft intake; the assets capability writes `assets/` |
| `analysis/` | sw-craft |
| `design/` | sw-craft (`_shared/references/design-handoff.md`) |
| `work/<group>/FEAT-NNN/` feature, tasks, `review/`, `diagrams/` | sw-craft |
| `work/<group>/FEAT-NNN/plans/` | sw-forge |
| `records/` | `record.py`, sw-craft |
| `.metadata/` | shared scripts; what is tracked and what is ignored: `_shared/references/graph-model.md` |

A group is a folder under `work/` and a line under `groups:` in `project.yaml`; the list is the
work order. The foundation is `work/foundation/FEAT-000/`, always first for the Dev line (it
never holds the BA line). A feature folder is found by its ID in any group: ask
`graph.py show <item>` for its path instead of building it by hand. `record.py regroup` moves
a folder; nothing inside it changes.

## Boards (INDEX.md)

In `fusion`, every folder above `.metadata/` has an `INDEX.md`. In `agents` there is none
(`_shared/references/audience.md`, Instead of a board). It is generated on every `finish.py`, never
edited, git-ignored, and always the same shape: six header lines, then one table row per child.

    # work/refunds
    Up: ../INDEX.md
    Holds: the features of group refunds
    Owner: sw-craft (features, tasks), sw-forge (plans)
    State: tasks round · 1/2 confirmed
    Next: update tasks of FEAT-002

| Board | Columns |
| --- | --- |
| root | the four stages, then each group: round, features done |
| `inputs/*` | kind, hash, used by |
| `analysis/*` | status, became |
| `work/` | round, features, tasks, built |
| `work/<group>/` | wave, feature, tasks, plans, built |
| `work/<group>/FEAT-NNN/` | wave, layer, status, depends on, plan, evidence |
| `…/plans/` | covers, fresh or stale, prompts written |
| `…/review/` | result, hash reviewed |
| `records/*` | status, affects, blocks |

Tracing. Down: follow the links and `Next:` from the root board. Up: `Up:` on every board.
Across: `used by` (source → idea, feature), `became` (idea → features), `affects` and `blocks`
(record → features). Fix a wrong board by fixing the files it reads and running
`graph.py build`, never by editing the board.

## What git tracks

Authored files and the truth flat in `.metadata/` are tracked; what scripts rebuild is
git-ignored (the list: `_shared/references/kernel.md`, Runtime root). The spec folder is either part of the
code repository (`shared`) or its own local repository that the code repository does not see
(`local`); `scripts/workspace.py repo get|set` shows and switches it.

## Rules

- Workspace setup may initialize Git according to its setup contract. Existing docs-only
  workspaces need no Git for ordinary work or delegation; checkpoint reports no-repo.
  Never initialize Git only to enable workers or a checkpoint.
- A program manifest wins over nested project files when resolving the root.
- Link projects with qualified IDs such as `REF:FEAT-001`.
- Never write outside `.specwright/` unless asked. `workspace.py init` never creates or
  changes a repository `AGENTS.md`. That file comes from the foundation feature, stands alone
  and does not name the kit. The document map is `.specwright/GUIDE.md`.
- Code with several apps (separate folders or git submodules, in one project or as a program):
  the root `AGENTS.md` is a guide to the apps with shared `docs/` for the big picture, and each
  app folder gets its own `AGENTS.md`, conventions, architecture and design
  (`_shared/references/foundation.md`, One app or separate apps).
- `inputs/assets/` holds user-provided references; only the assets capability writes there.
