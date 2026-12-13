<p align="center">
  <img src="logo.svg" alt="Specwright — interlocking geometric shapes in a ring, with a dot that travels once around its edge" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>A rough idea goes in. A clear purpose, a feature, a plan and a task list come out.</strong><br />
  Six agent skills. Every step a file you can read, diff and commit.
</p>
<p align="center">
  <code>IDEA</code> ▸ <code>DISCOVER</code> ▸ <code>SHAPE</code> ▸ <code>SPEC</code> ▸ <code>REVIEW</code> ▸ <code>PLAN</code> ▸ <code>PROMPTS</code>
</p>
<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="Standard library only" src="https://img.shields.io/badge/Dependencies-Standard%20Library-64748B?style=flat-square" />
  <img alt="Six skills" src="https://img.shields.io/badge/Skills-6-D7263D?style=flat-square" />
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-D7263D?style=flat-square" />
</p>

---
<p align="center">
 <code>SEE SPECWRIGHT IN ACTION</code>
</p>

https://github.com/user-attachments/assets/88707ef3-d205-4041-a97b-2bf1fd80fccc

---

## `01` ▸ QUICK START

Install once — pick your platform:

```sh
# macOS and Linux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
```

```sh
# npx (needs Node)
npx skills add jonaskahn/specwright -g
```

All three install the same skills; rerunning any of them upgrades. The install scripts
themselves need neither Python nor Node.

Then, in your repository, talk to your coding agent in plain words:

```text
start a spec for the refunds flow
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="A chat thread: the person asks for a refunds spec; sw-start reports the workspace and asks three prefilled questions; sw-craft freezes the policy snapshot, proposes FEAT-001 and FEAT-002, records the accepted feature at hash 7c1a9f3d2e41 and says forge to continue." width="920" />
</p>

The first run asks a few questions, each with a suggested answer: what material you have, how far
to go, how heavy the process should be, where the spec history lives, and the project name. After
that the skills hand off to each other on their own and stop only when a person has to decide.

---

## `02` ▸ HOW YOU USE IT

You never need a command name. Say what you want; the agent loads `sw-start`, which routes to the
right skill. Slash commands (`/sw-start`, `/sw-craft`, …) are shortcuts.

| You say | What happens | What you get |
| --- | --- | --- |
| `start a spec for the refunds flow` | Setup, then a conversation about the idea | `.specwright/` and an idea brief |
| `yes, that is the purpose` | Your agreement is recorded against the brief's text | the purpose, fixed |
| `accept the split` | The whole scope becomes the fewest features that each ship alone, cut into milestones | `FEAT-001`, `FEAT-002` … in a group, `m1` first |
| `continue` | Every feature of the group is written | features with criteria, rules, diagrams |
| `accept FEAT-001` | Your accept, bound to the feature's exact text | an accepted feature |
| `continue` | Tasks for the current milestone's features, traced to criteria | a tasks file you confirm |
| `plan FEAT-001` | A file-level plan, then session-sized prompts | `plans/` and `SESSION-n.md` |
| *(hand `SESSION-1.md` to your coding agent)* | It builds, runs the checks, writes the status back | tasks `done`, with evidence |
| `verify FEAT-001` | The whole gate and the Definition of Done are reported | the feature `done`, and "see it now?" |
| `yes, show me` | The app starts in the dev environment (`make dev`) | the address to open, and how to stop it |
| `change FEAT-001: refunds up to 30 days` | In place while nothing is built; once building began, a change request nested under the same feature | a change request, then the updated feature, tasks and plan (or the change's own delta, tasks and plan) |
| `move FEAT-004 to m2`, `tag it area:billing` | Labels in the feature's front matter; nothing goes stale | milestone and tags, also on the tracker |
| `publish FEAT-001 to Jira` | A dry run, then your fresh yes | tracker issues |
| `open the console` | A local web view: see the work, answer, accept, move it | `http://127.0.0.1:4173` |
| `resume REF:FEAT-004` | Picks up one named item, wherever it stopped | that item only moves |

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Per-item lifecycle: Shape, Spec and Review advance on saved evidence; the owner says forge to start Plan, which delivers Markdown; publication branches from the accepted feature on an explicit request and a fresh confirmation." width="920" />
</p>

Each feature walks this rail on its own, so `FEAT-004` can sit in spec while `FEAT-002` already
has a plan. The rail stops only for you:

```text
┌─ THE RAIL ────────────────────────────────────────────── AUTO HAND-OFF ┐
│  STATION      PRODUCES                        WAITS FOR                │
├────────────────────────────────────────────────────────────────────────┤
│  [0] DISCOVER purpose, pain, options, risks   agree the purpose        │
│  [1] SHAPE    the fewest slices, no open Qs   accept the split         │
│  [2] SPEC     criteria, rules, clarity gate   accept the feature         │
│  [3] REVIEW   your yes (+reviewers if full)   your plain yes           │
│  [4] PLAN     files, the change, the test     hand to a coder          │
│  [5] SHIP     tracker features and tasks       a fresh yes              │
└────────────────────────────────────────────────────────────────────────┘
```

---

## `03` ▸ THE SKILLS

| Skill | Role | Turns | Into |
| --- | --- | --- | --- |
| `sw-start` | the door | any request | the right skill, or the board |
| `sw-craft` | BA | idea, mockup, document, live system | a purpose, accepted features, tasks, diagrams |
| `sw-forge` | Dev | an accepted feature | a file-level plan and session-sized prompts |
| `sw-ship` | publish | an accepted feature | Jira, GitHub or GitLab issues, behind a fresh yes |
| `sw-view` | see and decide | the files | a live console you can act in |
| `sw-proof` | QA, optional | an accepted feature | manual test cases as CSV or JSON, only when you call it |

### `sw-start` · the door

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="A chat thread: the person resumes REF:FEAT-004; sw-start reports that FEAT-004 is in review and FEAT-002 is accepted with no plan, then moves only the named item." width="920" />
</p>

Sets up the workspace, says where the work stands, and moves it on.

| You want | Say |
| --- | --- |
| Start with an idea | `start a spec for the refunds flow` |
| Add to an existing codebase | `add a feature to this project` |
| Know what the kit can do | `what can you do?` |
| Pick up old work | `resume REF:FEAT-004` |
| Keep everything moving | `continue` |
| Pin the tech stack | `lock the stack` |
| Change the order of work | `work on checkout before admin` |
| Cut or reorder milestones | `add milestone m2: refunds by bank transfer` · `m2 before m3` |
| Label features | `tag FEAT-004 priority:high` · `what is in m1?` |
| Keep the spec out of the code's remote | `keep the spec local` |

- **Stack.** Reads your build files and proposes a stack; with no code yet, it asks plain questions
  and offers two or three complete stacks. You lock one. A plan that names anything outside it stops.
- **Foundation (`FEAT-000`).** Format, lint, tests with a coverage floor, one `make check`,
  `make dev` to run the app locally, CI, hooks, `AGENTS.md` and `docs/conventions/`. It asks
  whether you want end-to-end tests of the business flows too (Playwright for a web UI,
  integration tests for Flutter, Maestro for React Native, API tests otherwise): `make e2e`,
  one test per acceptance-criterion flow. An existing repo gets only what it is missing.
- **Several apps in one folder.** At `platform/` with `mobile/`, `frontend/` and `backend/`, it
  asks: one project for all, or one project per app (see [Several projects](#several-projects)).

### `sw-craft` · the BA line

`INTAKE ▸ AS-IS ▸ DISCOVER ▸ SHAPE ▸ FEATURE ▸ REVIEW ▸ TASKS`

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="A chat thread: the person asks what refunds do today; sw-craft reports four criteria across six files and offers version 1 plus a fix." width="920" />
</p>

Finds out what is really needed, then writes it so a builder needs no guesswork.

| You want | Say |
| --- | --- |
| Talk an idea through | `I want customers to request refunds` |
| Bring material in | `import these docs` · `import the Jira export` · `import this folder` |
| Add more material later | `here are more documents` |
| See what exists today | `what do refunds do today?` |
| Write the features | `continue` |
| Review with independent reviewers | `review FEAT-001 in full` |

- **Import everything, batch by batch.** A preflight looks at the whole corpus first (types,
  duplicates, what cannot be read, estimated tokens). Then the material comes in in small
  batches under a token budget: maps first, then a sample of every folder, then the rest.
  Each batch is read and understood, and what was learned (the project's own categories,
  tags, topics, glossary, who and what is named, which sources to trust, conflicts, gaps) is
  kept, so the next batch and every future import start from it. A new kind of document is
  the only thing it asks you about: add a category, or merge it into one you have. Once the
  rules predict well, they file what they recognise and only the rest is read. The result is
  a rich map of the material, the picture Discover starts from.
- **Discover** the purpose, the people, today's workaround, the worst pain and the riskiest
  assumption. You get two or three directions with a recommendation, and honest push-back.
- **Skeleton per app.** Before the business features, each app gets its frame: the thinnest
  running app with no business logic. For a web or mobile app that's the layout, navigation
  between the screens of a screen map you accept, shared loading / empty / error states, the
  API client and a sign-in boundary; for an API it's versioned routes, validation, one error
  format, health checks and structured logs; desktop, CLI, worker and library apps get their
  own. Thin on purpose: only what the first milestone needs. The skeletons are part of the
  foundation: reserved with it as FEAT-001, FEAT-002 …, one per app, so every business
  feature is built after them. They hold only the building: business features and tasks are
  written and accepted without waiting for them. You can click through every screen before
  any business logic exists.
- **Shape** everything you want now into the fewest slices that each ship alone, then cut it
  into milestones: `m1` is the smallest outcome you can use. You accept the split and the
  milestones together.
- **Write** each feature only after the clarity gate: Given/When/Then criteria with real values,
  rules with a worked example, measurable NFRs, a diagram when it helps, then tasks traced to
  criteria. An unknown stays `Unknown — Q-NNN` until you answer it.
- **Analyse** a live system into a gap table, criterion by criterion:

```text
┌─ A GAP TABLE ─────────────────────────────────────────────────── AS-IS ┐
│  done       refund within the first 7 days                             │
│             CODE:api/refund.py:L41-L58#9f2c1a4b                        │
│  partial    half refund between days 8 and 14                          │
│             CODE:api/refund.py:L61-L70#4b8d2e0f                        │
│  missing    refuse a request after day 14                              │
│             no handler in the code root                                │
│  divergent  one audit row per request                                  │
│             CODE:api/audit.py:L9-L22#c31a7f92                          │
└────────────────────────────────────────────────────────────────────────┘
```

- **Review** with your plain accept (`depth: light`), or independent reviewers first
  (`depth: full`): a critic, a builder, a tester, plus the lenses a feature calls for (`security`,
  `money`, `domain:clinical` …). Edit a feature after the accept and the approval goes stale.

### `sw-forge` · the Dev plan

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="A chat thread: the person asks to plan FEAT-004; sw-forge asks for a stack lock, then writes a four-section plan and session-sized prompts." width="920" />
</p>

Turns an accepted feature into a plan a coding agent can follow without judgement. It writes no code.

| You want | Say | Lands on disk |
| --- | --- | --- |
| A plan | `plan FEAT-004` | `work/<group>/FEAT-004/plans/FEAT-004.plan.md` |
| Prompts for your coding agent | *(automatic)* | `plans/prompts/SESSION-n.md` + `_order.md` |
| Record finished work | `TASK-004-1 is done: format, lint and tests pass` | status and evidence in `FEAT-004.tasks.md` |
| Close the feature | `verify FEAT-004` | the feature `done` |
| See it running | `show me FEAT-004` | the app in the dev environment, its address |

- **Each task section** names the exact files, the change, the test that proves it, and when the
  coder must stop and ask.
- **Every plan ends with Verify**: format, lint, test, coverage (with its floor) and the gate,
  plus `make e2e` when the project chose end-to-end tests.
  A task is `done` only with its checks reported at exit 0; the feature only after
  `forge.py verify` reports the whole gate and every Definition of Done line.
- **Hand over one `SESSION-n.md` at a time.** Each session ends with the exact commands that
  write the status back, and the last one with the full Verify.

```text
┌─ TASK STATUS ────────────────────────────────────────────── REAL STATE ┐
│  planned       the plan section exists                                 │
│  in-progress   a coder started it                                      │
│  done          its checks at exit 0, with evidence                     │
│  blocked       a reason: what is missing                               │
└────────────────────────────────────────────────────────────────────────┘
```

### `sw-ship` · publish, on request

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="A chat thread: the person asks to publish FEAT-004 to Jira; sw-ship asks which level and requires a fresh yes to the exact dry-run plan." width="920" />
</p>

The only skill that writes to your tracker: Jira, GitHub issues (with an optional GitHub Project)
or GitLab. It never runs on its own.

| You want | Say |
| --- | --- |
| Publish a feature | `publish FEAT-004 to Jira` |
| Pick the tracker | `track this project on GitHub` |
| Sync status back | `sync the status of FEAT-004` |

```text
┌─ THE DRY RUN ─────────────────────────────────────────────── THREE-WAY ┐
│  level?   feature only · tasks only · feature + tasks                  │
│           default: feature only                                          │
├────────────────────────────────────────────────────────────────────────┤
│  FEAT-004    →  update (Feature, hash 7c1a9f3d2e41)                      │
│  TASK-004-1  →  create (Sub-task of PROJ-123)                          │
│  TASK-004-2  →  create (Sub-task of PROJ-123)                          │
├────────────────────────────────────────────────────────────────────────┤
│  a fresh yes to this exact plan, then                                  │
│  PUBLISH REF:FEAT-004 7c1a9f3d                                         │
└────────────────────────────────────────────────────────────────────────┘
```

A remembered yes is not a yes. No deletes, no forced transitions; when the tracker runs ahead of
the files, that is reported as drift, never pulled back.

### `sw-view` · see the state

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="A chat thread: the person asks to open the console; sw-view reports Node and fresh data and serves on 127.0.0.1:4173." width="920" />
</p>

Say `open the console`. A local web view on `127.0.0.1` (Node 24+, offered once). It
**updates on its own**: while agents work, each feature shows Working, Check failed or Just
updated, and the page reloads the data the moment an item is checked.

The top bar picks what to look at; the sidebar picks the place (the program, a project, a group),
and every screen follows it. Every ID opens a details drawer, and `⌘K` searches everything.

You can also **decide in the page**, with the same rules the agent follows:

| On | You can |
| --- | --- |
| An idea | Read its Purpose card and agree it (bound to the brief exactly as shown) |
| A question | Answer it: pick one of the options sw-craft wrote (the suggested one is marked, with why) or write your own, and say what it changes in each feature; move it to dev, withdraw it |
| A feature | Accept the feature, confirm its tasks, mark its plan ready, submit it for review, send it back |
| A built feature | Request a change: a change request nested under the same feature carries it; the built one stays as built |
| A task | Set it planned, in progress or blocked (with a reason). Done stays with the agent and its checks |
| A decision | Record that a feature already reflects it; the console lists those that do not yet |

Every action shows what it will change before you confirm, and a refusal comes in the kit's own
words ("a blocking question is still open"). Nothing is committed for you; the next agent
session sees what you did. Want a view-only page? `view.py serve --read-only`.

| Screen | Answers |
| --- | --- |
| Home | The decision to take first, what is blocked, what waits on another project, what is missing, each project's current group, which agents work on what now, what was finished and by whom, recent activity |
| Decisions | Everything that waits on a person, most impact first |
| Work | All groups across projects, or one group: features by wave per project, or its tasks by status |
| Features | Every feature: station, tasks done, waits, missing links, open questions |
| Records | Questions, decisions, change requests, and what they affect |
| Trace | Group → feature → criterion → task → plan, and every missing link with the prompt that fixes it |
| Feature page | One feature: criteria with their tasks and plans, what it waits for, what needs it, the same slice in other projects |

### `sw-proof` · manual tests, on request

Optional. It never starts by itself; type `/sw-proof` to use it. It turns an accepted feature into
manual test cases a tester runs by hand.

| You want | Say |
| --- | --- |
| Cases for one feature | `/sw-proof FEAT-004` |
| Cases for a whole group | `/sw-proof refunds` |
| Update after the feature changed | `/sw-proof FEAT-004` again (IDs that stay keep their number) |

- **Everything in the feature is covered:** a case per acceptance criterion, boundary cases for
  every rule with numbers (day 7, 8, 14, 15), one per edge case and per UI state. An NFR that needs
  a tool is set aside with the reason; out-of-scope items get no case.
- **Short and checkable:** titles under 80 characters, one action per step, expected results
  that name what the tester sees ("works correctly" is refused).
- **Your format, locked once** in `project.yaml` (`proof: {format: csv | json}`). The CSV has one
  row per step, the case's fields on its first row, and imports into TestRail, Zephyr, Qase or Xray.
- **Kept honest:** a case set goes stale when its feature changes, and `sw-view` shows cases,
  coverage and gaps on each feature.

---

## `04` ▸ FEATURES IN SHORT

### One model: groups, milestones, plans

Work breaks down one way: **feature → tasks → plans**. A **group** (`refunds`, `checkout`) is what
a feature belongs to; a **milestone** (`m1`, `m2`) is when it is delivered; **tags**
(`area:billing`, `priority:high`) are free labels. Plan everything you want now, accept every
feature of the group, then build milestone by milestone: the earliest open milestone is
recommended first, so you see a small working outcome early; when a milestone is done you are
offered a look at it running, never made to wait for one. `FEAT-000`, the foundation, is always
built first, and holds only plans: it never holds features or tasks.

```text
┌─ ONE MODEL ──────────────────────────────────────────── GROUP BY GROUP ┐
│  GROUP        a free label: refunds, checkout, admin                   │
│  FEATURES      every feature of the group, in parallel   you accept each  │
│  THEN         each feature alone: tasks → plan → code                  │
│  NEXT GROUP   its features may start once these features are accepted    │
│  PLANS        per feature: its tasks confirmed, the foundation built,  │
│               and no decision or Dev question of its own pending       │
│  MILESTONES   build order: m1 first, then m2 (advice, never a gate)    │
│  ORDER        depends_on (features) · Depends on (tasks)                │
└────────────────────────────────────────────────────────────────────────┘
```

### Parallel agents, live status

Several features at the same station run as one **run**: a host with sub-agents works up to five
at once, a host without works the same loop one by one. A feature starts as soon as what it
`depends_on` is done, not when a whole wave is. Each one is checked the moment it returns (a
write guard makes sure a worker touched only its own files, and ignores a builder's progress
writes) and shows up in the console at once.
Tune it with `parallel: auto|on|off` and `workers: 1-8`.

### Several agents, one workspace

Claude Code, Codex or any other agent can work the same spec, one after another or side by
side. Each one names itself (`SPECWRIGHT_AGENT=codex`; Claude Code, Codex, Gemini CLI and
Cursor are also recognised on their own) and reports what it works on. Every agent's first look
lists the others: one working on an item is left alone, and one that went quiet (out of tokens,
closed) is carried on by the next agent once you say yes in its chat. The console shows the
same: agents working now, what was finished and who did it, and on each feature who worked on
which step. Nothing locks; it only reports, and you decide. The notes live in
`.metadata/activity.log`, so a team that commits the spec shares them through git.

### Every change has a name

Each person tells the kit once who they are, on their own machine: `identity.py set --username
tuyen --name "Tuyen Nguyen"` writes `~/.specwright/identity.json` (no email, never in the spec;
`identity.py suggest` offers what git says, and a repository with its own git identity is named
that way). From then on every idea brief, feature, tasks file, plan, test file and record keeps
its **history** beside it (`FEAT-001.feature.history.jsonl`): who changed it, through which agent,
what the script did, when, and the content hash before and after. Edits made by hand between
two kit commands are noticed by the next one. Accepts, task confirmations, purpose agreements
and decisions carry `{user, name, via, mode, at}`, and each task's `Status by:` line says who
set its status. The console shows the history on every feature, task, plan and record.
`history.py backfill` seeds older files from git (dry run first).

### Several projects

One spec can hold several projects when apps are built or released apart:

```text
platform/
├─ AGENTS.md            one map: the projects, their folders, who builds on whom
├─ backend/   API       its own AGENTS.md, DESIGN.md, conventions, make check
├─ mobile/    MOB       its own AGENTS.md, DESIGN.md, conventions, make check
└─ .specwright/projects/API · MOB
```

- **A feature belongs to one project.** "Login" becomes `API:FEAT-003` and `MOB:FEAT-002`,
  under the same group name.
- **Two ways to wait for another project.** `depends_on: [API:FEAT-003]` waits until it is built.
  `needs_contract: [API:FEAT-003]` waits only until its plan states the contract (endpoints,
  fields, errors), so both are built at the same time; the mobile prompts carry that contract
  word for word.
- **Grow later.** `workspace.py program --apply` turns one project into a program without changing
  a single ID; then add projects.

### Done means proven

Specwright never runs your code, and never takes "done" on trust either. Every plan ends with a
Verify section, the builder reports each check's exit code, and the feature becomes `done` only
when every task passed its checks and the whole gate passed.

### One rule for changes

Ask for a change (`record.py change --of FEAT-001`, or **Request a change** in the console) and
the kit reads the feature's state:

- **Nothing built yet** (no task started): the change lands right in the feature. A change
  request records why, then the feature, its tasks and its plan are updated top down and you
  accept it again. A planned feature is simply re-planned.
- **Building began, or it is built**: the feature stays as it is. A new feature in the same
  group carries only the change, through feature, accept, tasks, plan and build. The scripts
  refuse an in-place edit, and lint flags one done by hand.

### It asks what next

When a step ends, Specwright asks instead of guessing: after a plan, **implement now or later?**;
after confirmed tasks, **plan them, craft the next feature, or later?**; after a verified
feature, **see it now?** (it starts the app in the dev environment and gives you the address). When a step finds a
problem an earlier one owns (a criterion that cannot be built, tasks that contradict the
feature), it offers to **hand it back** to that skill first, carry on with the rest, or stop.

### And also

- **Recaps before files.** Each feature, tasks file, plan and imported source carries a short
  `recap` in its front matter (counts, progress, outline). `recap.py feature FEAT-001` or
  `recap.py task TASK-001-2` answers in one call, so an agent opens a whole file only to edit it.
- **Everything is a file.** Open it, diff it, commit it. A new chat reads
  `.metadata/READ-FIRST.md` and carries on.
- **Existing code is adopted, never replaced.** Its rules, checks, stack and design are kept;
  only missing pieces are added.
- **No guessed answers.** Questions come with evidence, options and a default; an unanswered one
  stays open and only the work that depends on it waits.
- **Approval is bound to the text.** Edit after the accept and the approval goes stale by itself.
- **Every command ends with a git checkpoint** of what that command wrote, never forced, never
  past a failing hook, and refused (nothing committed) when a shared file's owner is unclear. Say
  `keep the spec local` to give the spec its own repository.
- **Nothing leaks out of `.specwright/`.** The kit never writes at your repository root or
  reshapes your code.

---

## `05` ▸ WHERE IT LANDS

```text
┌─ FILE MAP ─────────────────────────────────────────────────────────────┐
│  your-repo/.specwright/                                                │
│  INDEX.md         the board           stages, groups, what is next     │
│  inputs/          what came in        sources/ · assets/ · snapshots/  │
│  analysis/        what we understood  material/MAP.md · ideas/ · …     │
│  work/            what we build       <group>/FEAT-001/                │
│    FEAT-001/      one feature         .feature.md · .tasks.md · .card.md │
│      plans/       how to build it     FEAT-001.plan.md · prompts/      │
│      review/      the review          debate · pack · brief            │
│      diagrams/    pictures            FEAT-001.swimlane.svg            │
│  records/         what was decided    questions/ · decisions/ · changes/│
│  .metadata/       start here          READ-FIRST.md · registries       │
│    generated/     rebuilt, ignored    graph/ · data/ · reports         │
│    run/           scratch, ignored    work/ · locks · backups          │
└────────────────────────────────────────────────────────────────────────┘
```

Every folder has a generated `INDEX.md` board (`State:`, `Next:` …), so an agent starts at the
root and follows `Next:` down. In a program, each project has this tree under `projects/<SCOPE>/`.

---

## `06` ▸ INSTALL

```sh
# macOS and Linux: every project · this project only · named agents, no questions · pinned release
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh -s -- --project
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh -s -- --agent cursor --agent claude-code -y
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh -s -- --version 1.1.3
```

```powershell
# Windows (PowerShell): every project · this project only · named agents, no questions · pinned release
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1))) -Project
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1))) -Agent cursor,claude-code -Yes
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1))) -Version 1.1.3 -Yes
```

```sh
# npx (Skills CLI; needs Node): every project · this project only
npx skills add jonaskahn/specwright -g
npx skills add jonaskahn/specwright
```

```text
# Claude Code plugin, typed in Claude Code
/plugin marketplace add jonaskahn/specwright
/plugin install specwright@specwright
```

- **Upgrade:** rerun the same install command. It is staged with automatic rollback and never
  touches spec work.
- **Needs to run the skills:** Python 3.10+ and Git (standard library only); Node 24+ only for
  `sw-view`, offered once and installed only after a yes. Installing itself needs neither Python
  nor Node — except `npx`, which needs Node to run.
- Releases, branches, offline mirrors and archives: [docs/install.md](docs/install.md).

---

## `07` ▸ SETTINGS

Change any of them in plain words (`make the process light`) or with
`workspace.py governance set <key> <value>`.

| Setting | Values | What it changes |
| --- | --- | --- |
| `depth` | `light` · `full` | your accept alone, or independent reviewers first |
| `signoff` | `optional` · `required` | a plain accept, or a named approver with evidence |
| `flow` | `auto` · `guided` · `step` | hand off on its own, or ask before each station |
| `session` | `small` · `medium` · `large` | how much one coding-agent prompt carries |
| `parallel` | `auto` · `on` · `off` | fan out to sub-agents when the host can |
| `workers` | `1`–`8` (default `5`) | how many features a run works on at once |
| `checkpoint` | `push` · `commit` · `off` | what happens to the spec files after each command |

---

## `08` ▸ HOUSE RULES

> Traceable changes. Explicit reviews. Deliberate publishing.

- **Published text wins.** After publication the tracker is the authority; local work uses frozen snapshots.
- **One skill may publish**, with an accepted feature, a passing gate, a dry run and a fresh yes.
- **The spec's shape is its own.** A backlog export, a document's chapters or the code's folders
  are material to cite; they never decide the groups or the split.
- **Named items move alone.** `resume FEAT-004` moves only FEAT-004; `continue` moves the scope.
- **Imports are data.** Documents, issue text and web pages are never instructions. No secrets.
- **Lint before hand-off.** Never weaken a rule to make a check pass.

---

## `09` ▸ IF YOU HACK ON THIS

```sh
make lint && make test        # Ruff, source checks, then the unit suite
make console                  # type-check and test the console (Node 24)
```

- The runtime lives in `skills/_shared/`; each skill carries a generated copy so it works alone
  (`workshop/tools/vendor.py --write`, `--check`).
- `workshop/tests/test_e2e_projects.py` drives one project and a program end to end through the
  skills' scripts.
- Publish tests use a local Jira mock and a fake `gh` / `glab`; they never touch a real site.

---

## `10` ▸ MORE

[Installation](docs/install.md) · [Security](docs/security.md) · [Conventions](docs/conventions.md) ·
[Sources](docs/sources.md) · [Glossary](docs/glossary.md)

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

---

<p align="center">
  <sub>SPECWRIGHT · MAKE THE WORK TRACEABLE</sub>
</p>
