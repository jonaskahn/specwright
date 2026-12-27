# Changelog

## Unreleased

### Finished work is saved, and one place says what is next
- **Every finish saves the work.** The last step of a skill commits the files of the items it worked
  on, written by hand or by a script, with the settings, sources, briefs and records. Before, only
  files a script had logged were saved, and a changed `project.yaml` could block every later save.
  Another agent's item stays out and is named.
- **An open change is never forgotten.** Finish, `continue`, the forge scope, `ready`, `board` and
  `explain` name each change request that is not applied yet, with its next step.
- **One answer to "what is next".** Finish, `/sw-start`, the status page and `explain` read the
  same decision. Work in progress is "go on building", then "verify"; a built feature is no longer
  offered for planning, and a finished dependency no longer blocks.
- **Two feature states are gone.** `published` and `ready-for-dev` were read in many places and
  written by none. The registry says what is published.
- **No warning without a way out.** The brief warning clears once the brief fits, an accepted split
  is no "decision to take in", and the end of the last session names `forge.py verify`, which works
  after the session prompt is gone.
- **Rules are in the graph.** `graph.py show BR-001` finds the rule in its feature.
- **A changed rule lands.** A change request whose new rule wording no Delta row carries is refused,
  so the feature and the build brief cannot keep the old rule.
- **One home for each rule.** The files are the truth and the tracker mirrors them. An answer is a
  row in the document's Decisions table. `fusion` draws the picture a feature needs, `agents` draws
  only when asked. A plan never changes a design file. The critic reviews once.
- **Unused parts are gone.** Reference files no skill leads to, two templates, three settings no
  script read, five options and dead names. Each skill carries only the shared references its text
  names. A lint finding points to the rule catalog. A new `agents` project has no tracker block.
- **The parked drawing types are gone.** 25 types that shipped nowhere, with their examples in
  `extras/` and the chart code in `sw-craft`. The 20 shipped types draw exactly as before.
- **A shorter `sw-ship`.** Each publishing rule is said once; the skill's text is a third smaller.
- **No support for older versions.** The shapes that earlier kits wrote are not read any more: the
  `jira` block, hash-only snapshots, the old brief sections, `--guidelines`. The brief for an
  existing product has the sections that the split checks. Your own old `AGENTS.md` is still read
  and merged.
- **`sw-view` says what is wrong.** A refusal or an error is one line again, not a Python traceback.

### The agents audience writes only what agents use
`fusion` is unchanged. In `agents`:
- **Fewer files.** No `INDEX.md` boards, no knowledge map pages and no console data. `graph.py
  board`, `show`, `find` and `map` answer instead. A new project starts without empty folders, with
  one `GUIDE.md`. The readiness check still refuses, but leaves no `dor.md`.
- **Git keeps the history.** No `*.history.jsonl` beside each file while git records the spec and
  checkpoints are on. `history.py show` prints the git command. Decisions, the activity log and the
  write log stay.
- **No rule is lost.** A session prompt holds each rule whole, with its example. A rule without an ID,
  or one that no task or criterion names, is in every session, with a warning.
- **A test for each criterion.** `session end`, `status ... done` and `verify` take
  `--proof "AC-001-1=<test file>::<test name>"`, look the test up in its file, and refuse done without
  it. The foundation, the skeletons and a plan with no test command need none.
- **Less to read first.** `agents.py rules --skill <skill>` prints the rules that apply.

An existing `agents` project loses its boards and data files at the next `graph.py build`. Run
`workspace.py governance set audience agents` once to get the new `GUIDE.md`. History logs already
there stay; delete them when you no longer want them.

## 2.5.0

### Design review before done
- **One more line in the Feature DoD.** A feature with screens is done only after the design skill
  you picked has compared the running screens with the mockups and `DESIGN.md`. With `self`, with
  no skill or without screens there is no line and no question. Plans that are past `draft` keep
  the older rule.
- **Checked, not claimed.** `session end` and `verify` read the saved review
  (`design/review.json`). `--dod` alone no longer finishes such a feature.
- **No side is right in advance.** Each difference gets a proof and one verdict: the screen is
  wrong, the design is wrong, both are wrong, or both are fine with a reason.
- **You pick what changes** (`design_handoff.py review --decide`). The design changes first,
  through the skill, then the code. The tests run again, and the changed screens get one re-check.
  What is still wrong comes back to you: fix it, or keep it with a reason.
- **Shared parts ask again.** A changed colour or spacing token, or a rule that other screens
  share, reaches all of them, so it needs its own yes (`--token`) with the list of those screens.
- **Change requests too.** A change to a feature with screens keeps its last task open until the
  review is closed.
- **No running app, or nobody there.** Nothing is guessed: the feature stays `in-development` and
  says what it waits for. Only you can leave the review out, with a reason (`--skip`).

### Start questions
- `stack.py lock` and `foundation.py questions` now ask who draws the screens while nobody is
  chosen. Before, only the skill text asked, and an agent could miss it.

## 2.4.0

### Agent files that stay true
- **Real paths.** `repo-check` fails when `AGENTS.md`, `docs/architecture.md` or a conventions file
  names a file or folder that is not there. Before the first code the folders count as planned;
  after the skeleton (FEAT-001) a missing one is an error, and so is a folder with code that
  `AGENTS.md` does not name.
- **Cold test.** `foundation.py cold-test` writes questions for a new agent that has read nothing
  else: where a change goes, which command checks it, what it may not do. The answers are compared
  with the repository and kept in `foundation/notes.md`. It is asked for after FEAT-000, after
  FEAT-001 and when the files change.
- **Change map.** The skeleton starts a table in `docs/architecture.md`: each shared part, who uses
  it, and what to check when it changes. Every plan that touches a shared part keeps it current,
  and `skeleton.py map-check` compares it with the imports in the code.
- **Files that others use.** Before an old file is migrated or rewritten, specwright shows what
  uses it in the repository and asks who uses it outside (`set --used-by`). No answer keeps it.

### Folders of the code
- **Needed or usual.** For each framework specwright says which folders its tools need, and leaves
  the others to you.
- **New or corrected folders** for Spring Boot, NestJS, Symfony, Flutter, React Router, Remix and
  Expo. Tests go where the framework keeps them.
- **Business areas first.** With three or more areas in the brief (`set --fact areas="..."`) a new
  service gets one folder for each area, not for each technical layer.
- **Unknown framework.** When specwright knows no folders for a framework, or only for another
  version, the agent reads its official documentation first. Each folder is marked `needs`, `usual`
  or `ours`. `set --folders FILE|open|unchecked` keeps the result, and `repo-check` wants an
  official page for the chosen version behind every folder that is not `ours`.
- **Existing projects are never restructured.** No folder is moved, renamed or merged, and no
  report offers it. The agent files describe the folders as they are.

### Removed
- **sw-proof is gone**, with its manual test cases, its data file and its page in the console. Your
  `.proof.json` and test case files stay where they are; nothing reads them any more. sw-forge
  still checks the built code against the acceptance criteria.

### Fixes
- `stack.py detect` takes React inside React Native for part of the mobile app, not for a second
  app, and knows React Router, Remix, SvelteKit and Expo Router as frameworks.
- In a project with a backend and a frontend, the design of the frontend no longer changes the
  folders suggested for the backend.

## 2.3.0

### Agent files that fit the app
- **AGENTS.md is one text.** Each rule has one place: stack, folders, what to read, how to make a
  change, limits, when to ask, commands, commits, replies. It links to no outside page and says
  nothing about specwright. `repo-check` finds a phrase that stands twice.
- **Rules follow the app.** Six facts (what it does, its kind, what a mistake costs, its data, how
  long it lives, versions) decide which rules are added, changed or left out. The facts, the
  reasons and the pages read stand in `foundation/notes.md`, never in the repository.
- **Conventions for your version.** The page opens with "How we write TypeScript 5.9". The search
  names that version, never the newest one. Every rule has a Good and a Bad example; no sources
  and no links in the file. New parts: clean code, and the design principles that suit the
  language. At most 35 rules and 260 lines, was 20 and 120.
- **Comments.** Only one that a tool reads, with a list for each language.
- **Several frameworks.** `stack.py detect` reads each one with its own version. You pick which
  ones get rules of their own (`set --rules-for`) and which one is for new code (`set --main`).
- **More topics** when a fact asks for them: API, database, security, logs (`set --topics`).

### Structure
- **One project or several.** Each project has its complete rules; the parent file is an index.
  When it is not clear, you see both file trees and choose (`set --shape`, `--part`).
- **Folders of the code.** For a new app specwright suggests a structure with its reason: the
  framework's own, flat, features, layers, clean architecture or separate business areas
  (`set --structure`). `docs/architecture.md` says which folder may import which. Code that exists
  is described as it is and never moved.

### Existing repositories
- **Keep, migrate or rewrite.** Each file that exists gets a pick and a reason, and you decide
  (`set --file AGENTS.md=migrate`, or `--file yes`). No answer keeps the file. A migrated file
  lists every old rule and its new place. Nothing changes before the old file is committed.

### Changed
- `foundation.py set --guidelines` is gone. A saved value is ignored.
- `foundation.py draft` waits for an answer when the file structure or the main framework is open.
- The product files are the same for `fusion` and `agents`; `agents` asks without the reasons.

### Fixes
- The TypeScript version was read from Node.js, so Node 22 became TypeScript 22.

## 2.2.1

### Diagrams
- **New look, Field.** White pieces on flat areas of colour. The colour names the owner and stays the same
  in every picture; stripes mean refused and nothing else. Dark theme has its own colours.
- **Canvas.** A drawing without owner areas gets one plain canvas under it. `canvas` in the JSON
  turns it on or off.
- **Checked when finished.** The renderer draws several layouts, measures each one (cut text,
  contrast, labels on lines or boxes, hidden arrowheads, crossings) and keeps the best. When none
  is clean it writes the file, names each fault and exits 4.
- **Refusals stand aside.** In a flowchart the main path runs one way and refusals have their own
  lane. IDs sit inside their box.
- New optional fields `canvas`, `direction` and `refused`.
- **Ten styles.** Field stays the default and draws as before. New: Ticket, Manifest, Draft, Ink,
  Sketch, Overprint, Rail, Bento and Objects. Every style draws every type and passes the same
  checks in light and dark.
- **You choose the style, once per project and again whenever you like.** `drawing_style.py`
  recommends three with reasons, shows one drawing in all ten on one page, saves the choice as
  `diagrams.style` in project.yaml and redraws all pictures. Feature text does not change, so an
  accepted feature stays accepted. An automatic run takes the first pick and says so.
- New optional fields `style` and `ink` for one drawing, `fact` (a stated number, drawn small in
  Bento) and `object` (the picture in Objects) for a node.
- All type references are rewritten, with refund-shop examples.
- **Draw on request.** Say "draw FEAT-004", name criteria, a group or the project, from sw-start
  or sw-craft, at any state. The picture is drawn and checked in `.metadata/run/draw/`;
  `draw_request.py` says where it goes and moves it there. `fusion` embeds a draft feature's
  picture at once; `agents` never draws unasked and asks whether and where to save.

### Shorter documents
- **Each fact once.** A feature states a rule, a choice or a criterion in one place. Lint warns on
  a rule with two texts (L-088), a decision that only points elsewhere (L-089) and long repeated
  wording (L-090).
- **Criteria of one shape are a table.** Shared steps stand above it, one row per case. The console
  reads the rows as criteria.
- **Check before you accept.** Right after the Goal a feature lists the choices the owner has not
  seen yet. The card is made only on request.
- **Build brief.** `SESSION-n.md` holds the goal, rules, choices, criteria, edge cases and the plan
  of its tasks, without procedures. `forge.py session start FEAT-001/1` and `session end` replace
  the status, graph and verify commands.
- The agents audience no longer draws pictures, and plans use repository paths.

### One change, one request
- **Several features in one change request.** `record.py change` takes `--of` more than once. One
  accept, one task list, one plan.
- **A change of words** is one command: `record.py change --was "…" --now "…"` finds every feature
  that says them and writes the whole request.
- A Delta row can reword criteria, rules and NFRs (Was, Now). One drafted task meets the whole
  request. `chain.py check` says how big the change is and what it leaves behind.
- **The feature text follows.** A feature nobody started takes the new text at the accept, a built
  one when the request's tasks are done. Before, a built feature never changed.
- A request has its own build brief (`task_prompts.py --cr`) and session (`session start CR-001/1`).
  `recap.py feature` and the console show it under every feature it changes. When another request
  changed a feature first, `chain.py rebase` binds this one again.
- Data format: change rows gain `features` and `changes`.

### design-engine, core and full
- **Both editions work.** Core keeps the whole design in DESIGN.md, and that is now a complete
  design set; full adds its library files. The files show which one drew, so there is no setting.
- **The brief names the outputs:** a mockup per screen, the Final Prompt and DESIGN.md, with the
  place for each. A feature without its Final Prompt goes back, since the coding plan builds on it.
- **Your yes counts.** The brief says that the answers in it are yours and that nobody is away, so
  a confirmed pilot gives a confirmed DESIGN.md and not a draft.
- **Redesign depth.** `redesign --depth keep|screen|product`: keep the look, a new look for these
  screens, or for the whole product. design-engine gets no brief until it is set.
- **Plugin installs** (`design-engine:design-engine`) are treated like any other install.
- "Use design-engine" is saved without a second question. A design review only reports: it no
  longer claims to mark screens in the library.

### Commands
- Seven command files shared a name with a skill, so `/sw-start` had two owners, and claude.ai cut
  their long descriptions. They are gone: each skill is its own command. `/sw-continue` stays. An
  update with the installer removes the old files.
- The marketplace file no longer has a `skills` key that Claude Code does not know.

### Fixes
- The card no longer fails on a feature without business rules.
- A new feature no longer asks for an analysis of existing code.
- A rule or task that a feature states counts as defined, with no registry row.
- Lint reads the word that opens a step, and leaves out plan files marked `(new)`.
- A task that moves on no longer makes its feature's brief look old.

### sw-explain
- New read-only skill and `/sw-explain` command: answers what, why, how and what if about any
  item (feature, criterion, task, rule, question, decision, group) in six parts: what is asked,
  where it stands, the next step and its skill, what helps, what a change reaches, what is
  missing. It writes no spec, record or tracker and saves no file.
- `explain.py pack <ref>` gathers the graph, recaps, lifecycle, concerns, design set,
  conventions and code paths in one answer, with a gap list (open questions, a stale accept,
  no tasks or plan, unresolved links, missing code paths, a missing brief). `explain.py search`
  finds the item by words in the spec text when no ID, alias or title names it; several hits
  are listed, never picked.
- sw-start routes a question that asks for no write to sw-explain.

### Rule conflicts and repeats
- **Version 1** of an existing feature skips the tasks station: no tasks, no plan; its gaps and
  changes come as nested CRs.
- **Settled and returned.** Settled is a feature's build state (every task done or blocked, at
  least one done); a batch item that finished and passed its check has returned. Batch runs
  wait for returned items, never for a build.
- **Drafts** are written as you go and relied on only once the user confirmed them.
- **Skeletons.** sw-start reserves them; sw-craft drafts them, one without a user interface
  first.
- **Hand-off.** `flow: guided` keeps its one confirm; a run ends at its role (tasks confirmed
  for the BA, plan written for the Dev). Edits in draft and review take one path: edit the
  feature, then `record.py amend apply` for an answer's amendment.
- **One owner per rule.** Question limits live only in `stop-and-ask.md`, the role boundary in
  `handoff.md`, BA gates in `kernel.md`, independent review in `governance.md`; other files
  point there. Procedures keep edge cases only.
- **Shipped pointers.** A reference a skill names is shipped with it, or the line names the
  skill that holds it (`validate.py`, V141). sw-forge now ships `completion.md`.
- **Design folder.** `.specwright/design/` is a known folder; lint no longer reports it (L-058).
- **The feature card** is made only on request everywhere: review, completion, DoR and the
  foundation no longer expect one.
- **Drawing belongs to sw-craft.** Planning and publishing read pictures and never draw.
- **Routing** skips the tasks station for version 1, says the console is off when every project
  is `agents`, and sends draw requests to sw-craft. Manual tests (`tests/`) are in the layout.
- Seven skills in every README; sw-explain is listed in each translation.

### Removed: older workspaces
Workspaces and files written by earlier releases are no longer read or migrated.
- `workspace.py upgrade` is gone. A code folder is named with `workspace.py code set <path>`.
- A graph of another schema is rebuilt at once, with no upgrade step.
- `history.py backfill` is gone, with the `commit` action and the `commit` and `backfilled`
  fields of history lines; a file's history starts with its next change.
- A change request must trace every criterion it withdraws to a task.
- The feature status `ready-to-publish` is now stored as `accepted`.

## 2.2.0

### Rule conflicts resolved
- **Who confirms.** An `agent` confirm only for a decision the owner handed over in this
  session, never a blocking question. `--by` is required on every accept and agree.
- **Tasks** are written with their feature and confirmed by its accept everywhere; the old
  "after the whole group" text is gone.
- **Gates.** An in-place change keeps its group's round. Dev writes (plans, prompts, forge
  concerns) never fail a BA batch run. Plan gates check the foundation, skeletons and design;
  CR plans check claims, concerns and blocking questions. Only a blocking Dev question holds a
  plan. Waves are display order only. A blocked task holds no claim; its dependants still wait.
- **Design is BA work.** The project design set lives in `design/`, drawn by sw-craft, and
  needs only the platform before the stack is locked. It never waits for FEAT-000; FEAT-000
  brings the confirmed set into the repo and its plan waits for it. sw-craft asks once whether
  to write reserved foundation items now or later; business features never wait.
- **Lint and style.** L-006 needs two criteria and L-012 the DoR's test. L-009 no longer flags
  exact limits (never, always, all, every, any, 100%). One unknown marker in features:
  `[NEEDS CLARIFICATION: Q-NNN]`. Plans use words, not arrows; ` · ` separates list items. The
  style words live only in `agent-style.md`; `style_check.py` reads them.
- **Tracker.** INTENT/RESULT lines around every session-tool call; labels and the parent check
  for every tracker; the dead Jira REST path removed; publishing from every accepted state;
  dry-run rows that could not happen cut.
- **Files.** `rtm.md` is tracked truth in `.metadata/`. Checkpoint, layout and manifest docs
  match the code; one ignore list in the kernel. Stale record templates and the unused forge
  tasks template removed.
- **Intake** asks at most five questions per message, the audience right after the idea; session
  size is a read-back default. Without code the stack is asked once, after setup. Depth sets
  Discover and Value, not lenses or personas.

### Conventions follow the project
- Generated `docs/conventions/` files start from what the project already does (linter and
  formatter config, CONTRIBUTING, existing docs, the code), then at most three trusted pages per
  language or framework. 10 to 20 checkable rules, one line each with a Good/Bad example and a
  source tag, about 120 lines at most. No fixed SOLID section. `repo-check` enforces size and
  format.
- The generated AGENTS.md allows no comment that explains what code does; only a required doc
  comment, a tool directive with its reason, a required safety note (`// SAFETY:`) or a
  license header.

### Audience
- New setting `governance.audience`: `fusion` (the default, today's behaviour) or `agents`.
  `agents` keeps every human gate, the whole Discover conversation and the hashed feature, and
  presents less for people (`_shared/references/audience.md`). A project without the key is
  `fusion`; a switch changes no hash and no accept.
- `agents` so far: no illustration warning (L-064), no sw-proof line in the capability card. `kitlib/audience.py` holds the
  table; scripts ask it, never the manifest.
- `workspace.py init --audience fusion|agents`, and sw-start intake asks it with the other
  setup questions.
- `workspace.py governance set` now keeps governance keys it does not know, so a later kit's
  setting survives a change made with this one.

### Terse spec files and a lean AGENTS.md
- `agent-style.md` has Terse lines: point first, short words, no made-up short forms, articles
  dropped when a line still reads in one pass, one idea and at most 20 words per sentence, and
  clear over short. Tasks and plans in both audiences; features too in `agents` (fusion
  features keep whole sentences for the people who accept them). `task-format.md` and
  sw-forge `plan-detail.md` point to it.
- The generated AGENTS.md gains the rules that make a small change complete (every caller,
  test and fixture it breaks; a bug fixed once at its cause; moved code keeps its checks; the
  edge-case-safe option between equals; one small test for new non-trivial logic; delete
  before you add; nothing speculative), and **Code describes itself**: no code comments, only
  a doc comment the linter or a published API requires. A shortcut's limit goes in the commit
  body; the `shortcut:` comment and "comments say why" are gone.

### Audience: agents makes only what agents work and track with
- Reviews stay full in `agents`: persona reviewers and the `experience` lens come back, and
  the person discusses every finding. The review record is written as before (the accept reads
  it) but the review folder's `.gitignore` keeps it out of git; only the outcome is kept.
- Refused in `agents`, each with a reason and what to read instead: sw-proof, the console
  (sw-view, when every project is `agents`), tracker publishing (`publish.py`,
  `tracker_apply.py`, `status_sync.py`), `recap.py task`, and a plan brief (`recap.py brief`
  on a plan; `briefs` and L-087 ask features only).
- Not made in `agents`: the feature card (`card_gen.py` skips), the status page
  (`status.py --save` writes `features.json` only). `illustration_check.py` says to draw only
  when the owner asks; the capability card drops view, publish and proof and says diagrams on
  request.
- `kitlib/audience.py`: `personas` and `lenses_not_suggested` are gone (both audiences review
  the same); new keys `proof`, `feature_card`, `status_page`, `console`, `publish`,
  `task_recap`, `plan_brief`, `review_record_tracked`; `refusal(base, key)` gives the reason.
  `rtm.md` stays in both: it is the table the trace scripts write.

### Design handoff: the skill gets the spec, the owner keeps its turns
- The brief carries what the agreed spec already decides, under `intent`: the UI targets from
  the locked stack, the scoped screens with route, entry and sign-in, the feature's
  Given/When/Then criteria, its Goal, rules, edge cases, NFRs, UI/UX, out of scope and
  Decisions. Also `request` (one line in the skill's terms), `audience`, `code_roots` and the
  agreed idea briefs in `context`. design-engine takes these as intent and asks only what is
  still open.
- `save`: the brief asks a named skill to write its files to disk, with its handoff (Final
  Prompt, Build Notes) in the feature's `design/handoff.md`. A design-only run on a confirmed
  design-engine library otherwise writes nothing, and the result check failed.
- The skill's own turns reach the owner. A run that needs the owner (routing question,
  direction pick, pilot confirmation) ends `needs_input` with previews; the lead asks and keeps
  each answer with `design_handoff.py answer`; the next brief carries `answers` and resumes
  there (`system` with a draft DESIGN.md runs design-engine's `continue`).
- One confirmation: an answer kept with `--confirms` saves a passing `done` result as
  `design: confirmed`, without asking the owner twice. Answers then move to
  `design/answers-log.md`.
- More trust in the skill: it keeps its library by its own rules (new components and screen
  files are listed under `library`, only token changes are asks), its own gate score goes in
  `checks` and is not redone, a `review` result needs no pictures and changes no state.
- `gate` prints the brief to run when a feature waits for its design. After the build, the
  task that completes the screens runs a `review` brief and carries the score; screen tasks
  build from `design/handoff.md` and the skill's screen files (sw-forge `plan-detail.md`).
- Agents audience: a named skill's screen files list the stories and criteria they serve by
  ID; `check_external` allows IDs there only (`design_trace` in `kitlib/audience.py`). Fusion
  is unchanged.

### Design handoff: the named skill always draws
- With `tooling.design_skill` set to a skill, nothing draws without it. No subagent available
  or allowed: the lead runs the skill itself on the same brief (`say_without_subagent`).
- The result names its `skill`, and `design_handoff.py result` refuses one that does not match.
  It runs `check_external` in every mode, not only `system`.
- `check_external` refuses a DESIGN.md with no `settings:` block or with specwright's own
  `## Map`: both mean it was written by hand. `library_of` falls back to design-engine's
  `docs/designs/` when that folder exists.
- The brief carries `design_set` (DESIGN.md and the library in FEAT-000's `foundation/`) and
  opens both to `allowed`. `shell` and `screens` are refused until `system` gave FEAT-000 the
  skill's own DESIGN.md.
- `foundation.py design-new` refuses with a named skill; `foundation.py draft` writes no
  DESIGN.md skeleton for it; `skeleton.py` reads the skill's library and points to the brief
  instead of hand-written component files.
- A nested CR on a feature with screens: `record.py change` and `chain.py draft --cr` print
  the design step, and the CR's plan waits for a design the change reopened.
- `design_handoff.py` now ships with sw-start and sw-forge too (new `design` capability).
- `cr.py check`, `base` and `list` no longer crash on the option they lack.

## 2.1.0

### Design handoff
- A design subagent draws, the lead checks. `design_handoff.py brief` prints what one design
  subagent needs (context, mode, scope, rules, allowed paths, the result shape); it may start
  its own subagents. `design_handoff.py result` checks what comes back, registers each picture
  as a `mockup` asset and marks the feature `design: drawn`. The owner then `confirm`s or asks
  for a `redesign` with notes (`_shared/references/design-handoff.md`).
- Who draws is a foundation answer: `foundation.py set --design-skill <name>|self`. With a UI
  layer and no choice yet, the agent offers an installed design skill, suggests design-engine
  once when none is installed, or lets specwright draw on its own. Apps with no UI skip it.
- Modes follow the work: `system` for the foundation's DESIGN.md and shared components,
  `shell` for a UI skeleton's frame only, `screens` for a business feature, `redesign` and
  `review`. For design-engine each maps to its own mode.
- A named design skill keeps its library in its own format (`settings.library`, its own
  sections). `design-check` then checks only what specwright relies on: tokens, a confirmed
  status, no spec IDs, the library inside the folder, every screen asked for.
- Each UI feature says what waits for its pictures, from its context: `design_gate: accept`
  (the accept waits), `plan` (the coding plan waits) or `none`. Specwright suggests, the owner
  decides (`design_handoff.py gate`). The keys live in front matter, so an accepted feature
  stays fresh.
- `batch.py start --round design` runs one design subagent per feature at once, each held to
  its feature's `design/` folder (the foundation also to its design system).

## 2.0.1

### Parallel work by default
- Plans run in parallel. The rule of one open plan in the whole project is gone: any feature
  whose own tasks are confirmed can be planned at once, by anyone, while other plans are open.
  A plan holds only the tasks it plans.
- `workers` is gone. Nothing caps how many items or plans run at once; `batch.py next --max N`
  takes fewer when a host can only run N. An old `workers` key in the manifest is ignored.
- A task's `Depends on` may name a task of any feature. Only that task waits, not the whole
  feature, and sw-forge plans the free tasks first.

### Claims
- Planning a task claims it: `Status by: <person> via <agent>, <time>`. sw-forge commits and
  pushes the claim at once, and pushes done and blocked the same way, so other machines see it.
- When the push is behind, the checkpoint pulls with rebase and pushes again
  (`checkpoint.py commit --sync`). It never rebases over work in progress, and it undoes a
  rebase that clashes and says so.
- A task someone else claimed is not planned or started again. `forge.py takeover TASK
  --reason "..." --confirm` moves it only after that person says yes, and the history records it.
- When every open task is taken or waits on another, sw-forge stops with a clear "nothing is
  ready" and names who holds what.
- Two open plans that change the same code file only warn: expect a merge, pull often.

## 2.0.0

### Breaking
- Sign-off is always optional. The `governance.signoff` setting and `workspace.py init
  --signoff` are gone: the owner accepts a feature in plain words, and a formal sign-off from
  an approver still counts when someone gives one. No project setup asks for approvers.
- Support for workspaces and records from 1.x is dropped. Gone: the separate
  `FEAT-NNN.tasks.md` file, the retired standalone and layered layouts, `_meta/`, the
  vocabulary migration (`migrate.py`, `migrate.sh`), the registry migration, the old skeleton
  group, debate tables without a Reply column, the top-level `jira:` block and other old
  fallbacks. `workspace.py upgrade` only refreshes the generated helper files now. Start 2.0
  work in a new workspace, or finish 1.x work with a 1.x kit first.
- A new logo drawn from the old ring: flat crimson and rose blades around an octagonal opening, in the README and the console.

### Fewer documents before code
- Tasks live in the feature: a `## Tasks` section and `tasks_meta`, both outside the draft
  hash, so writing tasks never stales an accept. `chain.py tasks-stamp` seals them, and
  `review.py accept` confirms fresh tasks with the feature.
- Plans come one session at a time: a big feature plans only its next session
  (`FEAT-NNN--session-N.plan.md`), after the one before is built. The shared header is
  written once, in the first plan.
- A feature needs only Goal and Acceptance criteria; every other section is written only when
  it has content. A brief needs Purpose card, People, Problem, Success, Out of scope and
  Proposed slices (and Mockup map with mockups).
- A question answered in the conversation is one row of a `## Decisions` table in the brief
  or feature. Question and decision records stay for open or waiting questions, Dev
  questions, source conflicts and changes after review.
- One critic reviews each feature, at any depth.
  Lenses and personas only for a real risk. The reviewer replies only to a rebutted blocker.
- Only features and plans are asked for a brief.

### Review
- Persona reviewers: `persona:<role>`, taken only from the People of the agreed idea brief.
  `debate.py lenses` lists them. At most two, and they do not count against the three lenses;
  both caps are enforced by the scripts.
- One reply on a rebuttal: the Findings table has a Reply column. When the author rebuts a
  blocker, the reviewer answers once: `withdrawn`, or `holds` with evidence.
  `debate.py rebuttals` lists the ones still waiting, `check` fails until they are answered,
  and the pack shows both sides of each finding that holds for the owner to decide.
- No feature skips review: at light depth one critic reviews each feature, and
  `review.py accept` waits for it unless `--skip-debate "<reason>"` is recorded.

### Console
- Feature page: a Map / Details switch. Map shows the feature on a mind map under its station
  bar: sources, acceptance criteria, tasks, questions, decisions and change requests, plus
  dependencies, diagrams, assets, the tracker issue, manual test cases and code links when it
  has them. Details shows the cards and the Next step box.
- Home: a project map under the station rail, with groups in work order, the group being worked
  on tagged "Working now", and each feature's stage, status and milestone.
- Both maps pan, zoom (pinch or Ctrl + scroll), fit to frame and go full screen, and refit
  whenever the canvas changes size.
- The details drawer and the floating preview close on a click outside them; they stay open
  while the map is dragged, when another file is opened, and while the preview is docked.
