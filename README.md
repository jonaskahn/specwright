<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Turn ideas into accepted specifications, tasks and implementation plans.</strong><br />
  Six coding-agent skills. Work saved as files you can read, diff and commit.
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Install

```sh
# macOS and Linux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
```

```sh
# Skills CLI (requires Node)
npx skills add jonaskahn/specwright -g
```

The script installers ask which agents to install for and default to all projects.
Use `--project` / `-Project` for the current project. Rerun to upgrade.

**Runtime:** Python 3.10+ and Git; Python standard library only. The local console
requires Node 24+. The script installers themselves need neither Python nor Node.
See [installation options](docs/install.md) for pinned releases and Claude Code plugins.

## Usage

In your repository, ask your coding agent:

```text
start a spec for the refunds flow
```

Specwright sets up `.specwright/`, asks about your scope and working preferences,
then guides you through purpose, feature split, specifications and tasks.
You approve the purpose, split and features, and confirm tasks before planning.

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Example conversation from a refunds idea to accepted features" width="920" />
</p>

Continue in plain language, or use `/sw-start`, `/sw-craft` and the other skill names:

```text
import these docs
continue
accept FEAT-001
plan FEAT-001
verify FEAT-001
change FEAT-001: allow refunds up to 30 days
open the console
publish FEAT-001 to Jira
resume REF:FEAT-004
```

Once a plan is ready, give `plans/prompts/SESSION-1.md` to your coding agent.
Run one session prompt at a time; each includes checks and commands to record progress.
Use `verify FEAT-001` after implementation to check completion evidence.

## How it works

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Feature lifecycle from shaping and specification through approval, planning and optional publication" width="920" />
</p>

- **Features** define outcomes, acceptance criteria, rules and constraints.
- **Tasks** trace implementation work to acceptance criteria.
- **Plans** name files, changes, checks and session-sized coding prompts.
- **Groups** organise related features; **milestones** set delivery order; **tags** label work.
- **Approvals** are tied to exact content. Changes can require renewed acceptance.
- **Completion** requires recorded check results and verification against the Definition of Done.

Features progress independently. Specwright writes specifications and plans;
your coding agent implements them and runs the checks. Tracker publication is optional
and requires an explicit request, a dry run and fresh confirmation.

### `sw-start` — set up and resume

Creates the workspace, reads saved state and routes requests. Use it to set the stack,
organise projects and milestones, or resume a named feature. `continue` advances the
current scope; `resume REF:FEAT-004` targets that item.

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="Resume one named feature from its saved state" width="920" />
</p>

### `sw-craft` — define the work

Imports source material, analyses existing behaviour, clarifies the purpose and splits
scope into features. Writes acceptance criteria, rules, diagrams and tasks, then collects
your approval. Unanswered questions remain explicit; full review adds independent reviewers.

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="Analyse existing refunds behaviour before specifying changes" width="920" />
</p>

### `sw-forge` — plan and verify

Turns accepted features and confirmed tasks into file-level plans and `SESSION-n.md`
prompts. Records implementation progress and verifies completion evidence.
Ask `plan FEAT-001`, then `verify FEAT-001` after the coding sessions.

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="Confirm the stack and generate an implementation plan with session prompts" width="920" />
</p>

### `sw-ship` — publish to a tracker

Publishes accepted features and tasks to Jira, GitHub or GitLab on request.
Choose features, tasks or both, review the proposed changes, then confirm publication.

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="Review and confirm a tracker publication dry run" width="920" />
</p>

### `sw-view` — browse and decide

Ask `open the console` for a local web interface at `http://127.0.0.1:4173`.
Browse work, dependencies and traceability; answer questions, accept features and confirm
tasks. Actions use the same validation rules as the agent scripts, and data updates as agents work.

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="Start the local console with current workspace data" width="920" />
</p>

### `sw-proof` — generate manual tests

Run `/sw-proof FEAT-001` or `/sw-proof refunds` to generate manual test cases from
accepted features. Output is CSV or JSON, with criterion coverage and gaps shown in
the console. This skill runs only when requested.

## Generated workspace

Specifications live in your project's `.specwright/` directory:

```text
your-repo/.specwright/
├── INDEX.md                         # Work board and next steps
├── inputs/
│   ├── sources/                     # Imported material
│   ├── assets/
│   └── snapshots/
├── analysis/
│   ├── material/MAP.md              # Source map
│   └── ideas/                       # Idea briefs
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Specification
│   ├── FEAT-001.tasks.md            # Tasks and completion evidence
│   ├── FEAT-001.card.md             # Feature summary
│   ├── plans/
│   │   ├── FEAT-001.plan.md
│   │   └── prompts/
│   │       ├── _order.md
│   │       └── SESSION-1.md
│   ├── review/                      # Review records
│   └── diagrams/                    # SVG diagrams
├── records/
│   ├── questions/
│   ├── decisions/
│   └── changes/
└── .metadata/
    ├── READ-FIRST.md                # Context for the next agent session
    ├── generated/                   # Rebuilt graphs, data and reports; ignored
    └── run/                         # Temporary runtime files; ignored
```

Folders include generated `INDEX.md` boards. In a multi-project workspace, each
project has its own tree under `.specwright/projects/<SCOPE>/`. Cross-project references
such as `API:FEAT-003` track build dependencies or shared contracts.

## Settings

Ask in plain language: `make the process light`, `lock the stack`, or `keep the spec local`.
Governance settings can also be changed with `workspace.py governance set <key> <value>`:

- `depth`: `light` (one critic reviews each feature) or `full` (builder, tester, and the
  lenses and personas each feature needs).
- `signoff`: `optional` or `required` named approval.
- `flow`: `auto`, `guided` or `step` hand-offs.
- `session`: `small`, `medium` or `large` coding prompts.
- `parallel`: `auto`, `on` or `off`; `workers`: `1`–`8` (default `5`).

Spec checkpoints have their own command: `checkpoint.py mode --set push|commit|off` (default `push`).

## Project structure

```text
specwright/
├── skills/
│   ├── _shared/                     # Shared Python runtime and references
│   ├── sw-start/
│   ├── sw-craft/
│   ├── sw-forge/
│   ├── sw-ship/
│   ├── sw-view/
│   └── sw-proof/
├── commands/                        # Slash-command wrappers
├── console/                         # Svelte console source
├── templates/                       # Document templates
├── hooks/                           # Agent hooks
├── docs/                            # Guides and SVG illustrations
├── extras/                          # Additional, unshipped resources
├── tests/                           # Skill-library tests
├── workshop/
│   ├── tools/                       # Validation, packaging and maintenance
│   ├── tests/                       # Runtime and end-to-end tests
│   ├── fixtures/
│   └── evals/
├── install.sh
├── install.ps1
├── migrate.sh
└── Makefile
```

Each distributed skill includes a generated copy of `skills/_shared/` so it can run independently.

```sh
make lint        # Formatting, Ruff and repository validation
make test        # Runtime and skill-library tests
make console     # Console type-check and tests (Node 24 tests run in Docker)
```

## More

[Installation](docs/install.md) · [Security](docs/security.md) ·
[Conventions](docs/conventions.md) · [Sources](docs/sources.md) ·
[Glossary](docs/glossary.md)

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
