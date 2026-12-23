<p align="center">
  <img src="logo.svg" alt="Specwright logo" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>Specs your coding agent can build from, agreed with you first.</strong><br />
  Seven skills for your coding agent. Everything is a Markdown file in your repository.
</p>

<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.es.md">Español</a> · <a href="README.hi.md">हिन्दी</a> · <a href="README.ar.md">العربية</a> · <a href="README.pt-BR.md">Português</a> · <a href="README.ru.md">Русский</a> · <a href="README.ja.md">日本語</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <a href="README.ko.md">한국어</a>
</p>

<p align="center">
  <img src="docs/diagrams/traditional-vs-specwright.svg" alt="Two ways to build. Traditional: idea, meetings and chat, a ticket, the agent guesses, review finds the gap, rework back to the ticket. Specwright: idea, a conversation that settles the questions, a feature you accept, tasks, session plans, the agent builds, verified against the criteria." width="920" />
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Why

- **A coding agent builds what it guesses.** When the request is a chat message, the gaps get
  filled in code, and you find them in review.
- **A spec that lives in a chat is gone tomorrow.** The next session, or the next person,
  starts over.
- **Nobody can tell what was agreed.** A ticket says what someone wanted, not what you
  accepted.

Specwright asks the questions first, writes the answers into a feature with acceptance
criteria and tasks, and ties your accept to the exact text. Your agent builds from that, one
session at a time, and the work is checked against the same criteria.

## When to use it

| You have | Specwright gives you |
| --- | --- |
| A new product idea | A short conversation, a brief you agree, features split into milestones |
| A feature to add to an existing repository | What the code does today, then the change as a feature |
| A change to something already built | A change request on the same feature, with its own tasks |
| Work to hand to coding agents | Session plans and prompts, each with its own checks |
| A team on Jira, GitHub or GitLab | The accepted features and tasks published, only when you ask |

Skip it for a one-line fix: just ask your agent.

## Where it runs

- **In your repository**, in `.specwright/`. Plain Markdown you can read, diff and commit.
- **Inside your coding agent**: Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot and more;
  the installer asks which.
- **On your machine**: the console is a local page, and the kit writes to Jira, GitHub or
  GitLab only when you publish.

## How

### Install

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
`-Project` for the current one). Rerun to update the skills. Skills need Python 3.10+ and Git,
with no packages; the console needs Node 24+. More in [installation options](docs/install.md).

### Start

In your repository, ask your coding agent:

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="Example conversation from a refunds idea to accepted features" width="920" />
</p>

### Every day

Keep talking, or call a skill by name (`/sw-start`, `/sw-craft`, …):

| You say | What happens |
| --- | --- |
| `continue` | Picks up where the work stopped and stops again for your decisions |
| `accept FEAT-001` | Ties your accept to the feature's exact text; a later edit asks again |
| `change FEAT-001: allow refunds up to 30 days` | Edits it in place, or opens a change request once work started |
| `draw FEAT-001` | A diagram of the feature, in your project's style |
| `explain FEAT-001` | Where it stands, what is missing, what a change would reach |
| `plan FEAT-001` | Coding sessions, each with a prompt for your agent |
| `verify FEAT-001` | Checks the built code against the Definition of Done |
| `open the console` | A local page to browse, answer questions and accept |
| `publish FEAT-001 to Jira` | A dry run first, then the publish you confirm |

When a plan is ready, give `plans/prompts/SESSION-1.md` to your coding agent, one session at a
time. Run `verify FEAT-001` when the code is done.

### For people, or for agents

`audience: fusion` (the default) writes for you, your team and the coding agent. `audience:
agents` keeps every question and every accept, and writes less for people: no console, no
tracker publishing, and pictures only when you ask for one.

## The seven skills

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Feature lifecycle from shaping and specification through approval, planning and optional publication" width="920" />
</p>

| Skill | What it does |
| --- | --- |
| `sw-start` | Sets up `.specwright/`, saves your settings, resumes work (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Imports sources, shapes the idea, splits it into features, writes criteria and tasks, draws diagrams, runs review. |
| `sw-forge` | Plans the next coding session, records progress, verifies completion. |
| `sw-ship` | Publishes to Jira, GitHub or GitLab, only on request, after a dry run you confirm. |
| `sw-view` | Local console at `http://127.0.0.1:4173`: browse, answer questions, accept, confirm tasks. |
| `sw-proof` | Manual test cases (CSV or JSON) from accepted features, only on request. |
| `sw-explain` | Read-only answers to what, why and what if about any item: state, next step, what is missing. |

## Workspace

```text
your-repo/.specwright/
├── INDEX.md                         # Board and next steps
├── inputs/                          # Imported sources, assets, snapshots
├── analysis/                        # Source map, idea briefs, shared diagrams
├── design/                          # The project design set
├── work/<group>/FEAT-001/
│   ├── FEAT-001.feature.md          # Spec, tasks and evidence
│   ├── plans/                       # Session plans and prompts
│   ├── review/                      # Review records
│   └── diagrams/                    # The feature's pictures
├── records/                         # Open questions, decisions, changes
└── .metadata/                       # READ-FIRST.md; generated and run files (ignored)
```

A multi-project workspace keeps one tree per project under `.specwright/projects/<SCOPE>/`;
references like `API:FEAT-003` link across them.

## Settings

Say it in plain words (`make the process light`, `lock the stack`, `keep the spec local`) or
run `workspace.py governance set <key> <value>`:

- `depth`: `light` (a shorter conversation) or `full` (every question area).
- `flow`: `auto`, `guided` or `step` hand-offs.
- `session`: `small`, `medium` or `large` coding prompts.
- `parallel`: `auto`, `on` or `off`.
- `audience`: `fusion` or `agents`.

Sign-off is always optional. Spec checkpoints: `checkpoint.py mode --set push|commit|off`
(default `push`).

[Installation](docs/install.md) · [Security](docs/security.md) ·
[Conventions](docs/conventions.md) · [Sources](docs/sources.md) ·
[Glossary](docs/glossary.md) · [Develop](docs/develop.md) · MIT, see [LICENSE](LICENSE) and
[NOTICE](NOTICE).
