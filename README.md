<p align="center">
  <img src="logo.svg" alt="Specwright — interlocking geometric shapes in a ring, with a dot that travels once around its edge" width="104" />
</p>
<h2 align="center">SPEC·WRIGHT</h2>
<p align="center">
  <strong>A rough idea goes in. A clear purpose, a story, a plan and a task list come out.</strong><br />
  Five agent skills. Every step a file you can read, diff and commit.
</p>
<p align="center">
  <code>IDEA</code> ▸ <code>DISCOVER</code> ▸ <code>SHAPE</code> ▸ <code>SPEC</code> ▸ <code>REVIEW</code> ▸ <code>PLAN</code> ▸ <code>PROMPTS</code>
</p>
<p align="center">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" />
  <img alt="Standard library only" src="https://img.shields.io/badge/Dependencies-Standard%20Library-64748B?style=flat-square" />
  <img alt="Five skills" src="https://img.shields.io/badge/Skills-5-D7263D?style=flat-square" />
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-D7263D?style=flat-square" />
</p>

---

## `01` ▸ QUICK START

```sh
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh
```

<p align="center">
  <img src="docs/diagrams/chat-session.svg" alt="A chat thread: the person asks for a refunds spec; sw-start reports the workspace and asks three prefilled questions; sw-craft freezes the policy snapshot, proposes FEAT-001 and FEAT-002, records the accepted story at hash 7c1a9f3d2e41 and says forge to continue." width="920" />
</p>

A few prefilled questions on a first run (what material you have, how far, how heavy, where the spec
history lives, session size, name). After that the
stations hand off on their own and stop only for a person: agree the idea's purpose, accept the
split, accept the story, answer a blocking question.

**Everything is a file.** Open it, diff it, commit it, hand it to someone else:

```text
┌─ WHERE IT LANDS ───────────────────────────────────────────── FILE MAP ┐
│  your-repo/.specwright/                                                │
│  INDEX.md         the board           stages, groups, what is next     │
│  inputs/          what came in        sources/ · assets/ · snapshots/  │
│  analysis/        what we understood  ideas/ · baseline/ · candidates/ │
│  work/            what we build       <group>/FEAT-001/                │
│    FEAT-001/      one feature         .story.md · .tasks.md · .card.md │
│      plans/       how to build it     FEAT-001.plan.md · prompts/      │
│      review/      the review          debate · pack · brief            │
│      diagrams/    pictures            FEAT-001.swimlane.svg            │
│  records/         what was decided    questions/ · decisions/ · changes/│
│  .metadata/       start here          READ-FIRST.md · registries       │
│    generated/     rebuilt, ignored    graph/ · data/ · reports         │
│    run/           scratch, ignored    work/ · locks · backups          │
└────────────────────────────────────────────────────────────────────────┘
```

The four top folders are the four stages, in order. A feature is one folder that holds
everything about it, inside the folder of its group ([one model](#one-model-groups-rounds-plans)).

A new chat reads `.metadata/READ-FIRST.md` and carries on. Nothing depends on remembering this one.
Every folder above carries a generated `INDEX.md` board with the same six lines on top (path,
`Up:`, `Holds:`, `Owner:`, `State:`, `Next:`) and one row per child, so an agent starts at the
root board and follows `Next:` down instead of opening folders. Git tracks
only what nothing can rebuild; `generated/`, `run/` and the boards are rebuilt by `graph.py build`,
and the hand-off files (session prompts, the review pack and reviewer brief) are written again on
demand, so they are git-ignored too.

**Nothing leaks out of `.specwright/`.** Briefs, backlog, stories, reviews, reports and prompts
all stay in that folder; the kit never drops a file at the repository root or reshapes your code.
If you do not want the spec pushed with the code, say `keep the spec local`: `.specwright/` gets
its own git repository, the code repository stops seeing the folder (through its private
`info/exclude`, not your `.gitignore`), and every checkpoint commits there. `workspace.py repo set
shared` goes back without losing that history. Publishing to a tracker works either way.

---

## `02` ▸ THE COMMANDS

Say what you want in plain words. Slash commands are shortcuts; an agent that hears no command
loads `sw-start` first and routes from there. `/sw-continue` resumes from wherever the work stands.

| Command | Role | Turns | Into |
| --- | --- | --- | --- |
| `sw-start` | the door | any request | the right skill, or the board |
| `sw-craft` | BA | idea, mockup, document, live system | a discovered purpose, then an accepted story, criteria, tasks, diagrams |
| `sw-forge` | Dev | an accepted story | a file-level plan, session-sized prompts |
| `sw-ship` | publish | an accepted story | Jira, GitHub or GitLab issues, behind a fresh yes |
| `sw-view` | see | the files | a read-only console |

Two roles, five skills. The BA and the Dev may be different people — then one word switches over.
One feature walks the rail after its split is accepted; its siblings mind their own stations,
so `FEAT-004` can sit in spec while `FEAT-002` already has a plan.

```text
┌─ THE RAIL ────────────────────────────────────────────── AUTO HAND-OFF ┐
│  STATION      PRODUCES                        WAITS FOR                │
├────────────────────────────────────────────────────────────────────────┤
│  [0] DISCOVER purpose, pain, options, risks   agree the purpose        │
│  [1] SHAPE    the fewest slices, no open Qs   accept the split         │
│  [2] SPEC     criteria, rules, clarity gate   accept the story         │
│  [3] REVIEW   your yes (+reviewers if full)   your plain yes           │
│  [4] PLAN     files, the change, the test     hand to a coder          │
│  [5] SHIP     tracker stories and tasks       a fresh yes              │
└────────────────────────────────────────────────────────────────────────┘
```

<p align="center">
  <img src="docs/diagrams/lifecycle.svg" alt="Per-item lifecycle: Shape, Spec and Review advance on saved evidence; the owner says forge to start Plan, which delivers Markdown; publication branches from the accepted story on an explicit request and a fresh confirmation." width="920" />
</p>

### One model: groups, rounds, plans

There is one way to break work down: **story → tasks → plans**, worked one **group** at a time.

```text
┌─ ONE MODEL ──────────────────────────────────────────── GROUP BY GROUP ┐
│  GROUP        a free label: refunds, checkout, admin                   │
│               a folder work/<group>/ and a line in project.yaml        │
│  STORIES      every story of the group, in parallel   you accept each  │
│  THEN         each feature alone: tasks → plan → code                  │
│  NEXT GROUP   its stories may start once these stories are accepted    │
│  PLANS        per feature, as soon as its own tasks are confirmed      │
│               one plan = a feature, one task, or a set of tasks        │
│  ORDER        depends_on (stories) · Depends on (tasks) → waves        │
├────────────────────────────────────────────────────────────────────────┤
│  chain.py status                  groups, rounds, every feature        │
│  workspace.py group list|add|order                the work order       │
│  record.py regroup FEAT-004 --group checkout      move a feature       │
└────────────────────────────────────────────────────────────────────────┘
```

- **A group is a label you choose**, in free text. It is named when a split is accepted, it is
  stored in `project.yaml`, and the list grows and can be reordered as features come. There
  is nothing above a feature except its group; other labels go in the story's `tags:`.
- **Stories first, then feature by feature.** All stories of the group are written first, in
  parallel, and you accept each. After that each feature moves alone: its tasks are written
  and confirmed, and it can be planned and built at once, without waiting for the tasks of
  the other features. The foundation (`FEAT-000`, group `foundation`) is always first.
- **Order survives parallel agents.** A story says what it needs in `depends_on`, a task in
  `Depends on:`. A run (`batch.py`) starts each item as soon as what it needs is settled, so a
  slow item holds back only the items that need it. A dependency that points to a later group,
  or a cycle, is reported before anyone starts.
- **Several apps, several projects.** Installed at `platform/` with `mobile/`, `frontend/` and
  `backend/`, sw-start offers one project per app (one project stays the default). A feature
  belongs to one project; one that needs another project's feature names it with its prefix:
  `depends_on: [API:FEAT-003]` waits until it is built, `needs_contract: [API:FEAT-003]` only
  until its plan states the contract, so both are built at once. Each app keeps its own
  `AGENTS.md`, `DESIGN.md`, conventions and gate in its folder; the parent gets one `AGENTS.md`
  that maps the projects and how they depend on each other.
- **Every host, one loop.** `batch.py next` claims what may start, `settle` checks one finished
  item and shows it in the console at once. A host with sub-agents runs up to `workers` items at
  a time (5 by default, `parallel: auto|on|off`); one without runs the same loop one by one.
- **A plan fits the amount of work.** `sw-forge` looks at the open tasks and the session size
  and suggests the cut: one plan for the feature, one per task, or one per set of tasks. You
  decide. A plan goes stale only when a task it covers changes.

### `sw-start` · the door

<p align="center">
  <img src="docs/diagrams/chat-start.svg" alt="A chat thread: the person resumes REF:FEAT-004; sw-start reports that FEAT-004 is in review and FEAT-002 is accepted with no plan, then moves only the named item." width="920" />
</p>

| You want | Say |
| --- | --- |
| Start in a repo with an idea | `start a spec for the refunds flow` |
| Know what the kit can do | `what can you do?` |
| Pick up old work | `resume REF:FEAT-004` |
| See the board for a group | `show the board for the refunds group` |
| Pin the tech stack | `lock the stack` |
| Change the order of work | `work on checkout before admin` |
| Keep the spec out of the code's remote | `keep the spec local` |
| Keep the run moving | `continue` |

Reads the build files (Maven, Gradle, npm, Python, Go, Flutter, .NET, compose, Terraform) and
proposes a stack profile. With no code yet, the **stack advisor** asks plain questions about the
app (who uses it, on what, what it keeps, budget, who looks after it), then proposes two or three
complete stacks with their tradeoffs, and you pick one. You may also decide later: sw-forge asks
before the first plan that writes code. You lock it once, bound to the profile's hash. Stories stay
technology-free; the plan names the stack once in its Context, and a task or plan naming technology
outside the lock stops the run.

Every project keeps **FEAT-000** (group `foundation`) for the foundation: structure, format, lint, tests
with a coverage floor, one `make check`, CI, git hooks, `.gitignore`, README, an `AGENTS.md` and `docs/conventions/`.
A new repo gets it set up; an existing repo gets only the pieces it is missing. Nothing is
written until you confirm which pieces you want. A repository that already has all of it skips it.

**Already have a codebase?** Say `add a feature to this project`. Specwright offers three
paths: discover existing repository docs and plans, use selected files or existing items, or
describe the change first. Discovery asks before scanning, works before `.specwright/` exists,
and leaves original files untouched. It proposes matches to existing groups, features, tasks
and plans; the owner confirms what to reuse, change, create or exclude. Discovery reviews
documents in batches of 50, with explicit coverage limits and source-change detection.

**No guessed answers.** At every stage, questions include evidence, options and consequences.
Unanswered decisions stay open; dependent work waits while independent work continues.
Suggested defaults and high-confidence code findings never count as acceptance. Ask to see
evidence, correct an interpretation, change scope or leave a question unresolved at any time.
Existing tooling is reused; Foundation proposes missing controls rather than replacing it.

### `sw-craft` · the BA line

`INTAKE ▸ AS-IS ▸ DISCOVER ▸ SHAPE ▸ STORY ▸ REVIEW`

<p align="center">
  <img src="docs/diagrams/chat-craft.svg" alt="A chat thread: the person asks what refunds do today; sw-craft reports four criteria across six files and offers version 1 plus a fix." width="920" />
</p>

- **Discover** what is really needed: a conversation about purpose, people, today's workaround,
  the worst pain, value, constraints and the riskiest assumption. Mockups are treated as one
  possible solution, not the spec. You get 2–3 directions (build, configure, test first, do
  less) with a recommendation, and honest push-back.
- **Shape** the agreed purpose into the fewest slices that each ship alone, starting with one
  thin end-to-end slice.
- **Import** documents, exports, emails and tracker issues as frozen, cited snapshots.
- **Analyse** a live system into a gap table, criterion by criterion.
- **Write** the story: criteria, rules, NFRs, diagrams, then the task breakdown, but only after
  the clarity gate: one clear purpose, no open question, no unresolved conflict.
- **Review** with your accept (`depth: light`), or independent reviewers first (`depth: full`):
  a critic, a builder and a tester for every feature, plus the lenses that feature calls for.
  `debate.py lenses` reads the story and proposes them with the lines that say why: `security`
  for a story about logins, `money` for one about refunds, `domain:clinical` for a ward list.
  No project kind has a fixed list, and a story that needs none gets none.

Nothing is invented to fill a template: an unknown stays `Unknown — Q-NNN` until you answer it.

Work moves **stories first, then feature by feature**: every story of the group is written in
parallel and accepted; then each feature gets its tasks and can be planned right away,
without waiting for the others. Implementation plans come **one feature at a time**: a new plan starts only when every task of the
open plan is done, and a feature that depends on another waits until that one is done
("depends on" always means "must be complete first", never "related to"). Each layer keeps
the hash of the one above it, and a decision made at
any stage flows back to every story, task list and plan it touches
(`_shared/scripts/chain.py status`). A feature reaches its plans on its own, as soon as its own
story and tasks are confirmed.

What a story carries: a one-sentence purpose, Given/When/Then criteria with real values,
business rules with a worked example, measurable NFRs, a diagram when it helps, and tasks traced to
criteria with a layer, a test command and a "stop and ask if" line.

For something already built, `analyse` writes a gap table — what the feature should do against what
code and tests do today, each citation going stale when the code changes:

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

The gaps decide the shape: nothing built → a new story; all done → version 1 of the live feature;
some gaps → version 1 plus a completion change; code wrong → a fix.

**Approval is bound to the text.** Edit the story after your accept and the approval goes stale by
itself. Old evidence cannot revive it.

### `sw-forge` · the Dev plan

<p align="center">
  <img src="docs/diagrams/chat-forge.svg" alt="A chat thread: the person asks to plan FEAT-004; sw-forge asks for a stack lock, then writes a four-section plan and session-sized prompts." width="920" />
</p>

An accepted story becomes a plan detailed enough to apply without judgement, then self-contained
task prompts packed into session-sized `SESSION-n.md` files; hand over one session at a time. No code is written here, and no code root is touched.

| Start from | Say | Lands on disk |
| --- | --- | --- |
| An accepted story | `plan FEAT-004` | `work/<group>/FEAT-004/plans/FEAT-004.plan.md` |
| The finished plan | *(automatic)* | `work/<group>/FEAT-004/plans/prompts/TASK-004-1.md` + `_order.md` |
| Real work | `TASK-004-1 is done — make test: 42 passed` | status and evidence in `FEAT-004.tasks.md` |

Each plan section names the exact files, the change itself, the test that proves it, the command
that runs it, the order against other tasks, and the condition under which a coder must stop.
Every plan ends with **Verify**: the format, lint, test, coverage and gate commands. A task is
done only with its checks reported at exit 0, and the feature only after `forge.py verify`
reports the whole gate and every Definition of Done line.

```text
┌─ TASK STATUS ────────────────────────────────────────────── REAL STATE ┐
│  planned       the plan section exists                                 │
│  in-progress   a coder started it                                      │
│  done          evidence: command, result, exit code                    │
│  blocked       a reason: what is missing                               │
└────────────────────────────────────────────────────────────────────────┘
```

A story never reaches `done` while a task is open or a criterion has no evidence. Hand `_order.md`
and the prompts to Claude Code or another agent, **one `SESSION-n.md` at a time** (a small feature is a single session; a task too big for one is flagged to split).

### `sw-ship` · publish, on request

<p align="center">
  <img src="docs/diagrams/chat-ship.svg" alt="A chat thread: the person asks to publish FEAT-004 to Jira; sw-ship asks which level and requires a fresh yes to the exact dry-run plan." width="920" />
</p>

The only skill that writes to the project's tracker: Jira, GitHub issues (with an optional
GitHub Project for status) or GitLab issues and work items. Each project picks its own
(`workspace.py tracker set`). It writes through a session MCP tool or, for GitHub and GitLab,
the `gh` / `glab` CLI, and it never runs on its own.

The question offers `feature only · tasks only · feature + tasks`. A story has no parent item
in the tracker: its group and tags travel as labels (`group:refunds`, `tag:mobile`). Every key
stays in the registry, and an update rewrites title, body, labels and blocking links but never
moves or re-parents what is already published.

```text
┌─ THE DRY RUN ─────────────────────────────────────────────── THREE-WAY ┐
│  level?   feature only · tasks only · feature + tasks                  │
│           default: story only                                          │
├────────────────────────────────────────────────────────────────────────┤
│  FEAT-004    →  update (Story, hash 7c1a9f3d2e41)                      │
│  TASK-004-1  →  create (Sub-task of PROJ-123)                          │
│  TASK-004-2  →  create (Sub-task of PROJ-123)                          │
├────────────────────────────────────────────────────────────────────────┤
│  a fresh yes to this exact plan, then                                  │
│  PUBLISH REF:FEAT-004 7c1a9f3d                                         │
└────────────────────────────────────────────────────────────────────────┘
```

A saved preference is not permission; a remembered yes is not a yes. No deletes, no forced
transitions, and an ambiguous create is checked on the remote before anything is retried. When the
tracker runs ahead of the files, that is reported as drift, never pulled back.

### `sw-view` · see the state

<p align="center">
  <img src="docs/diagrams/chat-view.svg" alt="A chat thread: the person asks to open the console; sw-view reports Node and fresh data and serves on 127.0.0.1:4173." width="920" />
</p>

A local, read-only console. It writes nothing but its own git-ignored build folder, needs Node 24+
(offered once, installed only after a yes) and serves on `127.0.0.1`. It updates on its own: while
a run is open, each feature shows Working, Check failed or Just updated, and the data reloads
the moment an item is settled or a task status is recorded.

| Screen | Answers |
| --- | --- |
| Home | What is next, how each group stands, what needs a person |
| Work | Group swimlanes in work order, one column per task status |
| Features | Every story, its station, its acceptance |
| Records | Questions, decisions, change requests, and what they affect |
| Group page | One group: round, next step, features by wave |
| Feature page | One feature and everything it is connected to |

---

## `03` ▸ INSTALL

### macOS and Linux

```sh
# every project
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh

# this project only
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh -s -- --project

# named agents, no questions
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh -s -- --agent cursor --agent claude-code -y

# a release, or a branch
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh -s -- --version 0.9.0
curl -fsSL https://raw.githubusercontent.com/jonaskahn/specwright/main/install.sh | sh -s -- --branch v0.9
```

### Windows

```powershell
irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1 | iex
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1))) -Project
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1))) -Agent cursor,claude-code -Yes
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/jonaskahn/specwright/main/install.ps1))) -Version 0.9.0 -Yes
```

### `npx`, plugin, air-gapped

```sh
npx skills add jonaskahn/specwright -g     # every project
npx skills add jonaskahn/specwright        # this project
python3 workshop/tools/install.py --target /absolute/path/to/spec-repo
python3 workshop/tools/package.py --zip --out dist
```

```text
/plugin marketplace add jonaskahn/specwright
/plugin install specwright@specwright
```

`npx` and the plugin read `skills/` from the repo, all 20 shipped diagram types (10 core plus
10 extended) included; another 25 are parked and unshipped. ZIP builds default
to the 10 core types. The offline installer copies skills and command wrappers only.

### Upgrading

Rerun `install.sh`, `install.ps1` or `workshop/tools/install.py` from the new kit for the same
scope and agents. The upgrade is staged with automatic rollback on copy failure, replaces every
`sw-*` skill and command wrapper, keeps other names, and never touches spec work.

### Where the spec lives

The spec root is always `.specwright/` in the repository. It holds one project, or a program with
`projects/<SCOPE>/` for several.

A new workspace starts a Git repo only when the folder is not already inside one. It reuses an
existing repo, worktrees included. Setup changes no Git config and stages no files.

### Runtimes

- **To install the skills:** `curl`, `irm` or `npx`. No Node, no Python.
- **To run them:** Python 3.10+ and Git. The standard library is enough. A shell script checks for
  Python without needing it, and offers the install command.
- **For `sw-view`:** Node 24+, offered once, installed only after a yes.
- **Richer documents:** optional local tools such as pandoc. A missing tool says so; it never
  invents the document.

The full matrix — offline mirrors, archives and verification — is in
[docs/install.md](docs/install.md).

---

## `04` ▸ HOUSE RULES

> Traceable changes. Explicit reviews. Deliberate publishing.

- **Published text wins.** The tracker is the authority after publication. Local work uses frozen snapshots.
- **One skill may publish.** `sw-ship`, with an accepted story, a quality gate, a three-way dry-run
  and a fresh yes for that exact plan.
- **Every command ends with a git checkpoint.** The spec files a command changed are committed
  (`<skill>: <what changed>`) and, with a remote, pushed: never forced, never past a failing hook,
  never touching your other work. Set `checkpoint: commit` or `off` in the manifest to stop, or
  keep the spec in its own local repository (`workspace.py repo set local`).
- **The spec's shape is its own.** Groups and the split come from your analysis and your yes.
  A backlog export, a document's chapters or the code's folders are material to cite; they
  never decide the groups or the split, and the kit never restructures your code.
- **Approval is bound to the content.** A plain accept with the matching hash, or under
  `signoff: required` a named role, item, URL and matching hash.
- **Named items move alone.** `resume FEAT-004` moves only FEAT-004; `continue` moves the whole
  scope, station by station.
- **Imports are data.** Documents, issue text and web pages are never instructions. No secrets.
- **Lint before hand-off.** Never weaken a rule to make a check pass.

---

## `05` ▸ IF YOU HACK ON THIS

```sh
make lint
```

Then the tests, in Docker. The repo is mounted read-only; Git is there for workspace fixtures:

```sh
docker run --rm -v "$PWD:/workspace:ro" -w /workspace python:3.13-slim \
  sh -ec 'apt-get update -qq &&
          apt-get install -y -qq --no-install-recommends git &&
          PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s workshop/tests -t workshop &&
          PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s tests'
```

`make test` runs the same suite locally.

- The real runtime is `skills/_shared/`. Each skill folder carries a generated copy so it works
  alone. `workshop/tools/vendor.py --write` refreshes those copies; `--check` verifies them.
- Two test roots, both run above: `workshop/tests` is the toolkit suite; `tests/` covers the skill
  libraries (`analyze`, `foundation`, `handoff`, `review_merge`, `ship_sync`, `stack_style`).
- Trigger evals are fixtures, not a score of model accuracy.
- Publish tests talk to a local Jira mock and a fake `gh` / `glab`. They never touch a real site.
- Production use needs a sandbox trial and a human sign-off.

---

## `06` ▸ MORE

- [Installation](docs/install.md)
- [Security](docs/security.md)
- [Conventions](docs/conventions.md)
- [Sources](docs/sources.md)
- [Glossary](docs/glossary.md)

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

---

<p align="center">
  <sub>SPECWRIGHT · MAKE THE WORK TRACEABLE</sub>
</p>
