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
  <img src="docs/diagrams/how-it-works.svg" alt="How Specwright works, left to right: describe the idea, settle the questions, accept the feature (not yet sends it back to change it), plan the sessions, build one session, check the criteria (not met sends it back for the next session), done with evidence." width="960" />
</p>

## Demo

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

## Why

<p align="center">
  <img src="docs/diagrams/two-ways.svg" alt="Two ways to build. The usual way: an idea in a chat message, the agent guesses the gaps, review finds them, and the work goes round again. With Specwright: the questions are settled first, you accept the exact text, sessions are planned, the agent builds one session, and the code is checked against the criteria." width="820" />
</p>

A coding agent builds what it guesses. When the request is a chat message, the gaps get filled in code and you find them in review. Specwright asks the questions first, writes the answers into a feature with acceptance criteria and tasks, and ties your accept to the exact text. Your agent builds from that, one session at a time, and the code is checked against the same criteria. It all stays in `.specwright/` in your repository, as Markdown you can read, diff and commit, and it works in Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot and more.

Skip it for a one-line fix: just ask your agent.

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

The installers ask which agents to set up, for all projects by default (`--project` / `-Project` for the current one). Rerun to update the skills. Skills need Python 3.10+ and Git, with no packages; the console needs Node 24+. More in [installation options](docs/install.md).

## Use cases

Ask your coding agent in your repository, in your own words. The lines below are examples; Specwright stops whenever a decision is yours.

### Turn an idea into features

```text
start a spec for the refunds flow
```

Specwright asks the questions your agent would otherwise guess, a few at a time, and writes the answers into a brief you agree. Then it splits the work into milestones and features, each with acceptance criteria and tasks. Say `make the process light` for a shorter conversation.

### Change what an existing repository already does

<p align="center">
  <img src="docs/diagrams/existing-repository.svg" alt="In an existing repository: you ask for the feature, Specwright reads what the code does, you confirm what is done, Specwright writes version 1 and then the change, and you accept the change." width="720" />
</p>

```text
add partial refunds to the checkout
```

When a request changes, fixes or completes something the code already does, Specwright first reads the code and asks you to confirm what is done. That becomes version 1 of the feature, and your request becomes a change on top of it, so nothing that works today is written over by accident.

### Accept exactly what gets built

```text
accept FEAT-001
```

Your accept is tied to the feature's exact text. Change one word later and Specwright asks you again. Plans are written only from accepted features.

### Change something after work started

<p align="center">
  <img src="docs/diagrams/change-request.svg" alt="A change to built work: you ask for the change, Specwright opens a change request, you accept it, the coding agent builds its tasks, and Specwright then updates the feature text." width="820" />
</p>

```text
change FEAT-001: allow refunds up to 30 days
```

Before anyone starts, the feature is edited in place and you accept it again. Once work has started, the change becomes one change request with its own tasks and plan, and the feature takes the new text when the last of those tasks is done. One change covers every feature that says the same words.

### Hand the work to your coding agent

```text
plan FEAT-001
```

sw-forge cuts an accepted feature into coding sessions, each with a prompt in `plans/prompts/SESSION-1.md`. Give your agent one session at a time. Several people can plan different tasks at once, and `session` in the settings sets how big a session is.

### Check the work is done

```text
verify FEAT-001
```

Checks the built code against the feature's criteria and the Definition of Done, records the evidence, and offers to show the feature running.

### Pick up where you stopped, and ask why

```text
continue
explain FEAT-001
what if we allow 30 days?
```

`continue` reads the saved state and goes on from where the work stopped. `explain` answers what, why and what if about any feature, rule, task or decision: where it stands, what is missing and what a change would reach. It never changes anything.

### Draw a picture when you want one

```text
draw FEAT-001
draw the refund flow as a swimlane in Rail
```

sw-craft draws one picture of a feature, a group or anything you describe, in your project's style or one of the ten you name, and checks it. It goes into a draft feature; an accepted feature keeps it beside the text. With `audience: agents` you choose whether and where to save it. Every picture in this README was drawn this way, in Rail.

### Share it with your team

```text
open the console
publish FEAT-001 to Jira
```

The console is a local page at `http://127.0.0.1:4173` where your team browses the work, answers open questions, accepts features and confirms tasks. Publishing to Jira, GitHub or GitLab happens only when you ask, after a dry run you confirm.

### Write manual test cases

```text
/sw-proof FEAT-001
```

sw-proof writes test cases for testers from an accepted feature, covering every criterion, rule boundary and UI state, as CSV or JSON. It runs only when you name it.

### Work only with agents

`audience: fusion` (the default) writes for you, your team and the coding agent. `audience: agents` keeps every question and every accept but writes less for people: no console, no tracker publishing, and pictures only when you ask.

## The seven skills

You rarely need their names: sw-start sends your words to the right one. Call one directly with `/sw-start`, `/sw-craft` and so on.

| Skill | What it does |
| --- | --- |
| `sw-start` | Sets up `.specwright/`, saves your settings, resumes work (`continue`, `resume REF:FEAT-004`). |
| `sw-craft` | Imports sources, shapes the idea, splits it into features, writes criteria and tasks, draws pictures, runs review, applies changes. |
| `sw-forge` | Plans coding sessions, records progress, verifies a finished feature. |
| `sw-ship` | Publishes to Jira, GitHub or GitLab, only on request, after a dry run you confirm. |
| `sw-view` | Local console: browse, answer questions, accept, confirm tasks. |
| `sw-proof` | Manual test cases (CSV or JSON) from accepted features, only when named. |
| `sw-explain` | Read-only answers to what, why and what if about any item. |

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

A multi-project workspace keeps one tree per project under `.specwright/projects/<SCOPE>/`; references like `API:FEAT-003` link across them.

## Settings

Say it in plain words (`make the process light`, `lock the stack`, `keep the spec local`) or run `workspace.py governance set <key> <value>`:

- `depth`: `light` (a shorter conversation) or `full` (every question area).
- `flow`: `auto`, `guided` or `step` hand-offs.
- `session`: `small`, `medium` or `large` coding prompts.
- `parallel`: `auto`, `on` or `off`.
- `audience`: `fusion` or `agents`.

Sign-off is always optional. Spec checkpoints: `checkpoint.py mode --set push|commit|off` (default `push`).

[Installation](docs/install.md) · [Security](docs/security.md) ·
[Conventions](docs/conventions.md) · [Sources](docs/sources.md) ·
[Glossary](docs/glossary.md) · [Develop](docs/develop.md) · MIT, see [LICENSE](LICENSE) and [NOTICE](NOTICE).
