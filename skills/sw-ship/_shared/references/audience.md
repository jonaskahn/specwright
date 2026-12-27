# Audience

Who the spec is presented for. One setting per project, beside `depth`, `flow`, `session` and
`parallel` (station skills: `governance.md`):

```yaml
governance:
  audience: fusion   # fusion (default) | agents
```

Read it with `workspace.py governance get`; change it with `workspace.py governance set
audience agents` (or `fusion`). A project without the key is `fusion`, exactly as before.

## What stays the same in both

Every human gate: the Purpose agreement, the split and milestones, the feature accept, the
tasks confirm, decisions, questions and concerns. The Discover conversation, research and
concerns, in full. Every review: the critic, the lenses the words call for (`experience`
included) and up to two personas, discussed with the person. The hashed feature (Goal,
Given/When/Then criteria, rules, NFRs, tasks), the plans, the session prompts, feature recaps
and briefs, `ready.tsv`, the RTM (`rtm.md` is the table the
trace scripts write; `rtm.json` reads from it), the Gherkin export, and every lint error.

So a switch either way changes no hash and no accept, and takes effect on the next step.
Record why with a DEC (`record.py dec new`).

## What `agents` changes

`agents` keeps the person in every decision and every review, and makes only what agents
work and track with. What a person would only read is not made.

| Step | `fusion` | `agents` |
| --- | --- | --- |
| Review record (`debate.py`) | `review/FEAT-NNN.debate.md` tracked in git | Written the same way (the accept reads it), but kept out of git by the review folder's `.gitignore`; only the outcome is kept: a fix in the feature, a Decisions row, a Q while still open, a DEC for a change after accept |
| Illustration (lint L-064, `illustration_check.py`) | Warns when a feature needs a picture | No warning; the chip says draw only when the owner asks |
| Drawing on request (`draw_request.py`, sw-craft `draw-on-request.md`) | A draft feature's picture is embedded at once | Drawn, then the person says whether and where to save it |
| Feature card (`card_gen.py`) | Only when someone asks for the file; the review pack and `recap.py feature` show the same | Skipped; read `recap.py feature` |
| Status page (`status.py --save`) | `.metadata/generated/status.md` and `features.json` | Neither |
| Console (sw-view) and its data files (`.metadata/generated/data/`) | Opens; every script keeps the files current | Refused, and no data file is written, when every project is `agents` |
| Boards (an `INDEX.md` per folder), the master `INDEX.md`, the knowledge map, `edges-in.tsv` | Written by `graph.py build` | Not written; ask a command (Instead of a board, below) |
| History log beside each spec file (`*.history.jsonl`) | Written by every script | Not written while git records the spec and checkpoints are on; `history.py show` prints the git command. Written as in `fusion` without git, or with `checkpoint: off` |
| Starter files (`workspace.py init`) | Every folder with a `.gitkeep`; `GUIDE.md` and `READ-FIRST.md` | A folder comes with its first file; `GUIDE.md` is the one guide |
| Readiness checklist (`review.py accept`) | Checked, and written to `review/dor.md` | Checked the same; no file |
| Tracker publishing (sw-ship) | Publishes on request | Refused (`publish.py`, `tracker_apply.py`, `status_sync.py`) |
| Task recap (`recap.py task`) | One task's recap | Refused; `recap.py feature` lists the tasks, the session prompt holds the task |
| Plan brief (`recap.py brief`, L-087) | Features and plans | Features only |
| Rules in a session prompt (`task_prompts.py`) | The lines that name a rule a task or criterion names | Each of those rules whole, with its example, plus every rule nothing names or that has no ID, with a warning |
| Proof of a criterion (`forge.py session end`, `status … done`, `verify`) | The checks and an evidence line | Also the named test of each criterion (`--proof "AC-001-1=<test file>::<test name>"`), found in its file; done is refused without it. Not for the foundation, the skeletons or a plan whose Verify names no test command |
| What a skill reads first | The rule files its SKILL.md names | sw-start, sw-craft and sw-forge: `agents.py rules --skill <skill>`, the same files without what only `fusion` or another skill uses |
| Spec wording (station skills: `agent-style.md`, Terse lines) | Features in whole sentences; tasks and plans terse | Features, tasks and plans terse |
| Questions about files and frameworks (`foundation.py questions`) | Options, the pick and the reason for it | The same questions; options and pick only |
| Choice of rules for `AGENTS.md` and the conventions (station skills: `conventions.md`, Keep the reason) | The person sees the table before the files are written: added, changed, left out, and why | No table; the agent goes on and reports the counts |
| Cold test of `AGENTS.md` (`foundation.py cold-test`) | The person sees each question and answer | The count and the wrong answers only |
| `foundation/notes.md` | Whole sentences | Short lines, same tables |
| Design files of a named design skill (`design_handoff.py`) | No spec IDs anywhere | Each screen file (without one, the handoff) lists the features and criteria it serves by ID; DESIGN.md and shared files stay ID-free |

### Instead of a board

| Question | Command |
| --- | --- |
| What is next, and where does each feature stand? | `graph.py board`; the rounds and waves: `chain.py status` |
| What can start now? | `graph.py ready` |
| Where is an item, and what links to it? | `graph.py show <any name or ID>` |
| What is in a folder? | `graph.py find --kind feat|task|q|dec|snapshot|asset [--status …]` |
| The whole project on one page | `graph.py map` |

A switch to `agents` takes the old boards and data files away at the next `graph.py build`; a
switch back writes them again.

The files of the product repository are the same in both, byte for byte.

The table is `kitlib/audience.py` (Spec wording and notes wording aside: no script reads them); scripts ask it (`profile`, `refusal`), never the manifest.
Each key has a value for both audiences. A refused step says why and what to read instead.
