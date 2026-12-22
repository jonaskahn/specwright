<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>From idea to accepted spec, tasks and coding plan, in your repo.</strong><br />
  Seven skills for your coding agent. Everything is a Markdown file you can diff and commit.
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
# Skills CLI (Node)
npx skills add jonaskahn/specwright -g
```

The installers ask which agents to set up, for all projects by default (`--project` /
`-Project` for the current one). Rerun to upgrade. Skills need Python 3.10+ and Git, with
no packages; the console needs Node 24+. More in [installation options](docs/install.md).

## Use

In your repository, ask your coding agent:

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Example conversation from a refunds idea to accepted features" width="920" />
</p>

Then keep talking, or call a skill by name (`/sw-start`, `/sw-craft`, …):

```text
continue
accept FEAT-001
plan FEAT-001
verify FEAT-001
change FEAT-001: allow refunds up to 30 days
open the console
publish FEAT-001 to Jira
```

When a plan is ready, give `plans/prompts/SESSION-1.md` to your coding agent, one session
at a time. Each prompt carries its own checks. Run `verify FEAT-001` when the code is done.

## How it works

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Feature lifecycle from shaping and specification through approval, planning and optional publication" width="920" />
</p>

A **feature** holds its goal, acceptance criteria and tasks; other sections appear only
when they have content. You accept it in plain words, and the accept is tied to its exact
text, so a later edit asks again. A **plan** turns it into coding sessions, one at a time.
Done means recorded checks pass against the Definition of Done. Specwright writes the spec
and plan; your agent writes the code.

| Skill | What it does |
| --- | --- |
| `sw-start` | Sets up `.specwright/`, saves your settings, resumes work (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Imports sources, shapes the idea, splits it into features, writes criteria and tasks, runs review. |
| `sw-forge` | Plans the next coding session, records progress, verifies completion. |
| `sw-ship` | Publishes to Jira, GitHub or GitLab, only on request, after a dry run you confirm. |
| `sw-view` | Local console at `http://127.0.0.1:4173`: browse, answer questions, accept, confirm tasks. |
| `sw-proof` | Manual test cases (CSV or JSON) from accepted features, only on request. |
| `sw-explain` | Read-only answers to what, why and what if about any item: state, next step, what helps, what is missing. |

## Workspace

```text
your-repo/.specwright/
├── INDEX.md                         # Board and next steps
├── inputs/                          # Imported sources, assets, snapshots
├── analysis/                        # Source map and idea briefs
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Spec, tasks and evidence
│   ├── FEAT-001.card.md             # Summary
│   ├── plans/                       # Session plans and prompts
│   ├── review/                      # Review records
│   └── diagrams/
├── records/                         # Open questions, decisions, changes
└── .metadata/                       # READ-FIRST.md; generated and run files (ignored)
```

A multi-project workspace keeps one tree per project under `.specwright/projects/<SCOPE>/`;
references like `API:FEAT-003` link across them.

## Settings

Say it in plain words (`make the process light`, `lock the stack`, `keep the spec local`)
or run `workspace.py governance set <key> <value>`:

- `depth`: `light` (a shorter Discover; Value may stay unknown) or `full` (every Discover
  area; Value must be answered). One critic reviews each feature at either depth; lenses and
  personas join only for a real risk.
- `flow`: `auto`, `guided` or `step` hand-offs.
- `session`: `small`, `medium` or `large` coding prompts.
- `parallel`: `auto`, `on` or `off`.
- `audience`: `fusion` (for you, your team and the coding agent) or `agents` (same
  approvals, less written for people).

Sign-off is always optional. Spec checkpoints: `checkpoint.py mode --set push|commit|off`
(default `push`).

## Develop

```sh
make lint        # Formatting, Ruff and repository validation
make test        # Runtime and skill-library tests
make console     # Console type-check and tests (Node 24 tests run in Docker)
```

`skills/_shared/` is the shared runtime; each skill ships a generated copy so it runs alone.
The console source is in `console/`, tests and tools in `tests/` and `workshop/`.

[Installation](docs/install.md) · [Security](docs/security.md) ·
[Conventions](docs/conventions.md) · [Sources](docs/sources.md) ·
[Glossary](docs/glossary.md) · MIT, see [LICENSE](LICENSE) and [NOTICE](NOTICE).
