# Foundation feature (FEAT-000)

Every project keeps one fixed ID for its repository foundation: **FEAT-000** "Set up project
foundation", in group `foundation`, always first in the work order
(`work/foundation/FEAT-000/`). The app skeletons, reserved with it, take FEAT-001, FEAT-002 …
(`skeleton.md`); product features follow them. The foundation covers structure, format, lint,
tests with a coverage floor, one `make check` gate, `make dev` (the app in the dev
environment), optional end-to-end tests (`make e2e`), CI, git hooks, `.gitignore`, a README,
`AGENTS.md` and `docs/conventions/` for coding agents. A codebase with a user interface also
gets `DESIGN.md` and its library, copied from the confirmed project design set, with its tokens
turned into code. The foundation never draws or owns the design (`design-handoff.md`, Design
is BA work). Every later task prompt relies on `make check` and
`AGENTS.md`; the "see it now" step after a built feature relies on `make dev`.

The foundation holds the Dev line, never the BA line, with no exception (`kernel.md`, Gates):
business features and their design are written, drawn, accepted and given tasks whether or
not FEAT-000 is accepted or built. Only **plans** wait for it (`chain.md`; the deferred
decision below holds plans only).

## Tests beyond unit tests (asked, optional)

`foundation.py questions` asks one question about end-to-end tests: tests that walk the
business flows of each feature's acceptance criteria against the running app. The recommended
tool follows the app (`kitlib/runapp.py`): a web UI → Playwright (in the UI app's language);
Flutter → `integration_test`; React Native → Maestro; no UI → API tests against the running
service with the language's own runner. The owner answers yes, names another tool, or no:

    foundation.py set --e2e yes                 the recommended tool
    foundation.py set --e2e cypress --e2e-command "npx cypress run"
    foundation.py set --e2e none                unit and integration tests only

Chosen, they become `make e2e` (in CI too, never in `make check`: they need the running app),
an acceptance criterion of the foundation feature (one sample flow), a step in `AGENTS.md` (How
to make a change), and an `E2E:` line in every plan's Verify (`sw-forge/references/plan-detail.md`):
each acceptance criterion that is a user or API flow gets its e2e test, and `forge.py verify`
needs `--check e2e=0`. Declined, the feature's Out of scope says so with the reason. Never set it
without the owner's answer.

## Run the app in development (`make dev`)

The foundation always adds `make dev`: start the app in development mode and print where to
open it (with several apps, it starts them all). The command comes from the framework and the
build tool (`kitlib/runapp.py`, e.g. `pnpm dev` for Next.js, `uv run fastapi dev`, `bin/rails
server`); an unknown one is left for the implementing agent and the criterion stays. The owner
can name it: `foundation.py set --dev "docker compose up" --dev-url http://localhost:8080`.

## When (any depth)
- New repository: set the foundation up from scratch.
- Existing repository: `foundation.py analyze` lists what each code folder (or the repo) has and
  lacks among gate, format, lint, tests, ci, agents, hooks, ignore, readme. Offer only the
  missing pieces, as an update; never replace a working setup.
- `complete: true` → no FEAT-000 is created and nothing waits on it.
- New repository: after the stack step (locked, proposed or skipped). Existing code: scan it
  first, then the stack step (Existing code, below). Offer it once. The owner has three
  answers: set it up (below), decline (`foundation.py set --decline`; never offered again in
  this scope), or **decide later** (`foundation.py set --defer`).

## Existing code: adopt, never replace

A repository with code already has its own rules, checks, stack and sometimes design. The
foundation **adopts** them. Scan first, before any question:

    foundation.py scan            read every code folder; print the work list
    foundation.py scan --write    the same, and keep the result in the project file

Per concern the scan answers `create` (nothing there), `migrate` (there, in an older or
different shape), `merge` (the rules live in another tool's file), `current` (nothing to do)
or `none` (does not apply):

| Concern | What the scan reads | Typical work |
| --- | --- | --- |
| stack | build and pin files (`Cargo.toml` + `rust-toolchain.toml`, `package.json`, `pyproject.toml`, `go.mod`, `Gemfile`, `composer.json`, …) against `stack.yaml` | record the stack the code uses (`stack.py detect --write`); settle any difference with the owner; lock it |
| agents | `AGENTS.md`, and `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, Copilot instructions | bring it to the current sections, each rule in one place; remove what an earlier version left (a lock hash, a `Source:` line) and any pointer to the spec folder; link the conventions; carry over rules that only another file has |
| design | `DESIGN.md` and `docs/design/` through the design check; design facts in the code (Tailwind config, token files, Featurebook) | the project design set adopts them (`design-handoff.md`): old files keep every token, component and screen; or the set is drawn from the values the code already defines |
| conventions | `docs/conventions/`, and `CONTRIBUTING.md`, style guides, architecture notes | write the missing language and framework files from the project's own rules first, then trusted guides (see Conventions follow the project); the project's rule wins |
| tooling | Makefile, formatter, linter, tests, CI, hooks | add only what is missing; `make check` calls the commands that already exist |

`--write` keeps one line per concern under `foundation:` in `project.yaml` (`mode: adopt`,
the day of the scan, the state of each concern). A later session then knows the project was
adopted and what was found. `foundation.py draft` scans again and refreshes it.

Order on existing code:

1. `foundation.py scan --write`; show the work list to the owner.
2. Stack: `stack.py detect --write`, settle differences, `stack.py lock`. The stack is the
   one the code uses; the foundation upgrades nothing.
3. The foundation questions (the design question appears when the stack has a UI layer).
4. `record.py accept-split --foundation --by …`, then `foundation.py draft --feat FEAT-000`. The
   feature says "This is an existing codebase", lists what was found, and gains acceptance
   criteria for it: what already works keeps working, the stack is the one the code uses,
   the existing agent rules are brought up to date (each action named), the existing design
   documents are migrated and not rewritten, existing coding rules are carried over first.
5. The agent never settles a rule, a token or a version the existing and new files disagree
   on: it goes to the owner.

A repository whose scan is `complete` needs no foundation feature. `start.py` offers the
foundation with `mode: adopt` and the work list whenever an existing repository has anything
to create, migrate or merge, also when no file is missing.

## Decide later (deferred)

The owner may not want to choose tools at sw-start or sw-craft time, for example before the
first feature is shaped. `foundation.py set --defer` records that, keeps any answer already
given, and stops sw-start and sw-craft from offering it again.

The decision then waits for sw-forge. `forge.py scope` returns `gate: foundation` when the
selection holds a feature that writes code (`code:` not false) and the decision is still
deferred, and lists the features waiting on it. Ask once, with three options:

| Choice | Then |
| --- | --- |
| Set up now | `foundation.py questions`, then `set` with the answers (this clears the deferral). Hand over to sw-craft: reserve FEAT-000, draft, review. Forge plans FEAT-000 in the first wave; coding features wait for it (`readiness`) |
| Decline | `foundation.py set --decline`; plan the features as asked |
| Not now | `forge.py scope … --foundation-later`; plan as asked. Still deferred: the next forge run asks again |

Documentation-only features (`code: false`) never wait on the decision. Drafting the feature
(`foundation.py draft`) also clears the deferral.

## One app or separate apps

Most projects are **one app**: one language and one framework at the repo root (a Next.js,
Django, Rails or Laravel app, one web app, one mobile app, a CLI). The foundation then has one
set of tools, one `make check` at the root and one `AGENTS.md`, and never splits the work into
"frontend" and "backend".

Use **separate apps** only when the user has them, each in its own folder with its own
language or build (for example `api/` in Go and `web/` in TypeScript). Then each folder is a
**sub-project**, plain folder or git submodule alike, laid out like this:

```text
AGENTS.md            index: each app, its folder and stack, which file to read for which
                     change, how a contract between apps changes, the commands for all
Makefile             runs every app's own Makefile (`$(MAKE) -C api check` ...)
docs/                the big picture shared by every app: overview.md, architecture.md,
                     integration.md (contracts), getting-started.md, deployment.md,
                     glossary.md, decisions/ (cross-app ADRs)
api/                 AGENTS.md (complete rules for this app, "Work with the frontend"),
                     Makefile, docs/architecture.md, docs/conventions/<lang|framework>.md
web/                 the same, plus DESIGN.md and docs/design/ when it draws a UI
```

The root guide repeats no rule of an app. Every app's rules, conventions and design
are its own, never copied from another app. An app's folder defaults to its layer name; save
another with `foundation.py set --layer backend --folder services/api` (`.` puts an
app at the root: its complete rules then open the root `AGENTS.md`, and "Other projects in this
repository" follows them). A folder that `.gitmodules`
declares is a git submodule: its `AGENTS.md` works when cloned alone, so it points to nothing
outside, and says to commit there first, then the new pointer in the parent.
`repo-check` reads the guide, the shared docs and every app folder.

### Ask when the structure is not clear

A wrong structure touches every file, so it is clear before any file is written
(`kitlib/filetree.py`). Facts decide first:

| What is found | What happens |
| --- | --- |
| One app | one project, no question |
| Apps in their own folders, read from there by `stack.py detect` or declared as git submodules | several projects, no question |
| An API and a UI in the stack, and no folder yet | ask |
| A folder with its own package file that the stack does not name, shared code such as `packages/ui` included | ask whether it is a project of its own |
| An `AGENTS.md` where the structure would have none | ask, and keep the file until the answer |

`foundation.py questions` puts these questions first. Show each option with its `trees` entry in
a code block, so the person sees the files they will get, then the pick and `why`:

```text
A. Two projects inside one repository (my pick)
   AGENTS.md            index of the projects
   docs/                how the projects fit together
   backend/AGENTS.md    complete rules, docs/conventions/
   frontend/AGENTS.md   complete rules, docs/conventions/, DESIGN.md
B. One project
   AGENTS.md            complete rules
   docs/conventions/    rules for the code
   DESIGN.md            the design
```

- Save the answer with the `save` command of the option: `foundation.py set --shape single|split`,
  `set --part packages/ui=own|part` (`own`: it gets its own files; `part`: it follows an app).
- The answer is kept with the folders seen then. Only a new folder asks again.
- While a question is open, `foundation.py draft` writes nothing and names it. With nobody there
  to answer, report the question and stop there.
- Do not invent layers: a stack entry exists for each app the user has, not for each part of one.

## Several projects (a program)

In a program every project has its own FEAT-000, and everything it sets up lands in that
project's code folder, never in the parent: `mobile/AGENTS.md`, `mobile/DESIGN.md`,
`mobile/docs/conventions/`, `mobile/docs/design/`, `mobile/docs/architecture.md`,
`mobile/Makefile`, its CI and hooks. The feature says so ("Where: every file lands in
`mobile/`"), and the plan's `Files:` paths start with that folder. Each project's `AGENTS.md`
gains a "Work with ..." section from the features that wait for another project: who owns the
contract and in which order it changes.

The parent folder holds one file of its own: the **program map** `AGENTS.md`
(`foundation/program/AGENTS.md` beside each project's feature, `kitlib/program.py`): every
project with its folder, what it does and what it is built with, which file to read for which
change, and the order in which a contract changes. It repeats no rule of a project. Beside it, `foundation/program/docs/` holds the parent's shared big-picture
documents (the same set as for separate apps). Each project's foundation adds or refreshes its
own line in that map; an existing map or document is merged, never replaced.

A program project with no code folder of its own gets no foundation: `foundation.py draft`
refuses and names the command that registers the folder (`analyze.py roots --add`). It never
falls back to the parent folder, which would put one project's rules on all of them.

## Confirm before writing
1. Show the missing pieces in plain words, one line each, with what each one gives (e.g. "CI:
   every push runs `make check`").
2. Ask which ones the user wants: all, some, or none. **Nothing is reserved, drafted or
   written before this answer.** A piece the user leaves out goes into the feature's Out of
   scope with their reason.
3. Record their choice with the split decision (`--by`: `governance.md`, Who confirmed).

## Design documents (UI codebases)

`foundation.py questions` widens its last question when the stack has a frontend, mobile or
design layer. Its output then carries `design` (`ui_layers`, `mockups`, `saved`, `undecided`,
`skill`).

**Who draws.** With a UI layer, also settle who draws (`design-handoff.md`, Who draws) and
save it with `--design-skill <name>|self`. The drawing itself is BA work in the project design
set; the foundation only copies the confirmed set in.

- With at least one mockup or image (an asset, or an image file under `inputs/sources/`):
  AGENTS.md + DESIGN.md with screens written now, AGENTS.md + DESIGN.md with screens written
  per feature, AGENTS.md only, or none.
- With no picture: AGENTS.md + DESIGN.md with the design rules now and each screen written by
  its feature, AGENTS.md only, or none.

Save the answer with `--ai-workflow` and `--design foundation|per-feature|none`. **The decision
is always saved, `none` included**; a UI stack with no `design` in `stack.yaml` is undecided.
Pick `foundation` only when the mockups cover the confirmed features. When the spec lists
behaviours no mockup shows, pick `per-feature` and say why in the feature's Out of scope.
`foundation.py analyze` lists `design` as missing only for a UI codebase.

**The question depends on the stack, so it is asked again when the stack gets a UI layer.**
Questions asked while the stack was deferred or had no UI layer never showed the design
option. Afterwards:

- `stack.py lock` prints `foundation: …` when the locked stack has a UI layer and the saved
  answers hold no design decision;
- `start.py` shows `foundation.design: undecided` with the action;
- `foundation.py draft` refuses (exit 2) and `foundation.py design-check` reports it.

In each case: run `foundation.py questions`, ask only its last question, save `--design`, and
run `foundation.py draft --feat FEAT-000` again (a changed accepted feature goes back to review).

## Explore before asking (runtime)
- Run `foundation.py analyze`: it names which of the gate, formatter, linter, tests, CI and
  AGENTS.md each code folder already has. The feature adds only what is missing and never
  replaces a working setup.
- Read `stack.py show` and `foundation.py questions`; they prefill tool choices per layer.
- With web search, check each proposed tool's official docs for its current stable release and
  recommended setup; mention a notable alternative in one line. Never pin a version from
  memory; the implementing agent pins current versions in the lockfiles.
- Ask the questions with options and recommendations (limits: `stop-and-ask.md`): each
  carries `batch`; ask batch 1, then batch 2. Unanswered → unresolved; never replace existing
  tooling, invent a coverage floor or choose end-to-end tests for the owner. Continue only
  independent work.

## Steps
1. Only if the owner explicitly selects the displayed defaults: `foundation.py set --defaults`.
   Otherwise save only their choices with `set --layer <l> --build/--format/--lint/--test`,
   `--coverage N`, `--ci`, `--hooks`, `--e2e yes|<tool>|none`, `--ai-workflow AGENTS.md|none`
   per answer (`--dev` and `--dev-url` only when the owner names how the app starts).
   Tooling lives in `stack.yaml` under `tooling`, outside the stack lock hash.
2. Reserve it with the owner's yes, on its own: `record.py accept-split --foundation --by …`
   (optionally `--bo BO-NNN`). It creates FEAT-000 in group `foundation`; combining it with product
   items or another group is refused, and a second foundation is refused.
3. `new_feature.py --reserved FEAT-000`, set `links:`, then `foundation.py draft --feat FEAT-000`.
   It fills the feature sections and writes reference files: `work/foundation/FEAT-000/foundation/Makefile`,
   `AGENTS.md`, `notes.md` (facts about the app and the rules they change; it stays in the kit,
   `conventions.md`) and a skeleton per language and framework under `docs/conventions/`
   (see "Agent files are written when the feature is implemented"). It does not write `CLAUDE.md`, `GEMINI.md` or `DESIGN.md`;
   with a UI stack and no saved design decision it refuses. Before the foundation's **plan**,
   `foundation.py design-check --feat FEAT-000` prints no findings: the project design set is
   there and confirmed (`design-handoff.md`).
4. Continue as any feature: consumer checks, illustration check, hash, finish → review.

## Rust tooling

Rust profiles use Cargo, rustfmt and Clippy. `make test` runs the tests once, through
`cargo-llvm-cov`, which enforces the chosen line-coverage floor; doctests, which it skips, run
after it when the workspace has a library. `make setup` adds llvm-tools-preview and installs
cargo-llvm-cov when missing. The implementing agent provisions rustfmt and Clippy with
reviewed current versions; generating the foundation feature installs nothing.
The Cargo workspace must have a committed lockfile before the generated `--locked` checks run.

## Other language presets

| Language | Build | Format / lint | Tests and coverage |
| --- | --- | --- | --- |
| C, C++ | CMake presets | clang-format / clang-tidy | CTest + gcovr |
| PHP | Composer | PHP-CS-Fixer / PHPStan | PHPUnit + configured coverage script |
| Ruby | Bundler | RuboCop | RSpec + SimpleCov |
| Swift | Swift Package Manager | swift format / SwiftLint | swift test + llvm-cov |
| Kotlin | Gradle | Spotless with ktlint / Detekt | JUnit 5 + Kover |
| JavaScript | npm or pnpm | Prettier / ESLint | Vitest + V8 coverage |

Java, TypeScript, Python, Go, Dart/Flutter, Rust and C# keep their presets.
Aliases include C++, cpp, C#, c-sharp, golang, JS and TS (case-insensitive).
JavaScript does not require TypeScript or a tsc check. Kotlin uses Kotlin-specific tasks.

These are foundation contracts, not tool installations or complete build configurations.
The implementing agent creates the referenced configuration before declaring the feature done:
- C/C++: dev, coverage and release configure/build presets, coverage test preset, format,
  format-check and lint targets, and compiler coverage instrumentation. gcovr excludes tests.
- PHP: PHPUnit coverage driver and Composer test:coverage script enforcing the chosen floor.
- Ruby: RSpec, SimpleCov started before application code, minimum coverage, and rake build task.
- Kotlin: Spotless, Detekt and Kover plugins with the chosen verification threshold.
- Swift: implement coverage-check to export llvm-cov data for the target platform and enforce
  the chosen floor. The generated target fails explicitly until configured; it never reports
  coverage success without measuring it.
- JavaScript: package build script, formatter/linter configuration and Vitest coverage floor.

Do not pin tool versions from memory. Verify supported releases and setup before implementation.

## What the feature guarantees
`make setup | fmt | fmt-check | lint | typecheck | test | build | check | dev` (and `e2e` when
chosen); coverage below the floor fails; CI runs `make check` (and `make e2e`) and blocks merges; `AGENTS.md` holds the
rules an agent follows, each in one place;
`docs/conventions/` holds one sourced file per language and framework; structure follows the
stack convention. With design
documents, `DESIGN.md` and its library are the confirmed set, copied unchanged, its tokens are
code, and `AGENTS.md` sends UI work to `DESIGN.md` first.

## One rule, one place

An agent that meets a rule in two places has to work out whether they differ, so `AGENTS.md`
says each thing once (`kitlib/agentfile.py`). Each section owns one topic:

| Section | Owns, and no other section says it |
| --- | --- |
| Opening lines | what the app is, what a mistake costs, which rule wins when two conflict |
| Stack | the versions code is written for |
| Where things are | the folders, and what each may hold (`kitlib/structures.py`) |
| Read before you write | which file to open for which change: conventions, `DESIGN.md` with a UI |
| How to make a change | the order of work: understand, define done, choose, change, verify, report |
| Work with the ... | several projects only: who owns the contract, in which order it changes |
| Limits | what never to do |
| Stop and ask | when to ask, how to ask, what to do with no answer |
| Commands | what each command does, the coverage number |
| Commits | the message format |
| Replies | the wording of answers and reports |

- A section with nothing to say is left out: no `DESIGN.md` row without a design, no `make e2e`
  without that test, no table of files with `--conventions none`.
- Rules about code, the comment rule included, are in `docs/conventions/`.
- Every rule is an order with one meaning. Do not write "should", "try to" or "if possible".
- Which rules this app needs comes from facts about it: `conventions.md`, before you write one.
  A rule for this app goes in the section that owns its topic.
- `foundation.py repo-check` lists under `warnings` each phrase of six words or more that stands
  twice, in `AGENTS.md` or in it and a conventions file, and each link to an outside page. Code,
  commands and tables do not count. Say it once, or tell the owner why it stays.
- No word that only makes sense in the kit: no lock, hash, acceptance criterion or item ID.
  `repo-check` fails on the exact lines an earlier version wrote; a team's own words are free.

With several apps each app folder gets this complete file for itself, and the root file is an
index of them (One app or separate apps). The generator does not write `CLAUDE.md`.

## Agent files are written when the feature is implemented

`foundation.py draft` writes **reference** files beside the feature
(`work/foundation/FEAT-000/foundation/`). The real files are written by the coding agent, in
the repository, when it implements the task. Three rules are acceptance criteria of the
feature, so the tasks trace to them and the session prompt carries them:

1. **`AGENTS.md` holds its own rules.** It is written from the reference file, in one voice.
   It links to no page outside the repository and names no source.
2. **An existing `AGENTS.md` is merged, never replaced.** Read it first. Keep every rule it
   has; add only the sections it lacks; do not write the same rule twice. Where an existing
   rule and a new one disagree, change neither: show both to the owner and ask
   (`_shared/references/stop-and-ask.md`). An existing file under `docs/conventions/` keeps
   every rule no tool enforces; rule 3 says when it wins and when to ask.
3. **Conventions follow the project, then trusted sources.** One file per language, one for the
   main framework and one for each library the owner picked (`conventions.md`, Several
   frameworks): `docs/conventions/<language>.md`, `docs/conventions/<framework>.md`
   (`foundation.py questions` lists them under `agent_files`). The basis is *Software
   Engineering at Google*, ch. 8 "Style Guides and Rules": a rule must pull its weight,
   optimize for the reader, stay consistent with the code, and leave to a tool what a tool
   can enforce.
   1. **Read the project first**: formatter and linter config, `.editorconfig`,
      `CONTRIBUTING.md`, existing `docs/conventions/` and a few typical code files. The
      project's rule wins over a guide; the rule then says `differs from <guide>`.
   2. **Light research for the locked versions**: at most three trusted pages per language or
      framework: the official guide (PEP 8, Effective Go and Go Code Review Comments, Rust API
      Guidelines, Kotlin coding conventions, Effective Dart, the framework's own docs), a widely
      used guide (Google style guides) or a known book for a principle. No blogs, no AI
      summaries.
   3. **Keep a rule only if it pulls its weight**: a reviewer can check it, no tool enforces it,
      and it can happen in this project. Name the formatter and linter once on the `Tooling:`
      line instead of copying their rules. A principle (SOLID, KISS, DRY, YAGNI) appears only as
      a concrete rule where it changes code in this stack, never as its own section.
   4. **One rule is one imperative line** of at most about 15 words with a source tag, then a
      Good and a Bad example of at most three lines each. A tag points to `## Sources`, which
      numbers every page and project file used, each with the date read.
   5. **Short**: 10 to 20 rules and at most 120 lines per file.
   6. **No comments in code.** Each language file already holds the finished `## Comments` part:
      no comment, except one a linter, a formatter, a type checker or the build reads
      (`kitlib/codenotes.py`). A framework file points to it. With `--conventions none` the rule
      stands in `AGENTS.md`. Existing comments on lines that do not change stay.
   7. **Ask the owner only** when two project sources disagree, a project rule is unsafe or
      deprecated, or the project's own rules alone pass 20
      (`_shared/references/stop-and-ask.md`).

   ```markdown
   ## Errors
   - Wrap an error with context; never drop it. [1]
     - Good: `return fmt.Errorf("load user %d: %w", id, err)`
     - Bad: `if err != nil { return nil }`

   ## Sources
   1. Go Code Review Comments, https://go.dev/wiki/CodeReviewComments, read 2026-12-21
   ```

   `foundation.py set --conventions none` drops the files.

`foundation.py repo-check --dir <repo>` passes before the task is done: `AGENTS.md` names
every conventions file, every conventions file has sources and no `UNKNOWN`, holds at most 20 rules
in at most 120 lines, every rule has a source tag or an example, and no file names the
specification tool.

Run it with `--feat FEAT-000` too and it also checks the notes: each fact has an answer, each
rule that was added, changed or left out has a reason.

Tell the owner in the read-back which conventions files the
foundation will write; they are defaults, not questions.

## Repository files stand alone

`AGENTS.md`, `docs/conventions/`, `DESIGN.md`, the Makefile, CI files and the README are the
product's own files. None of them names Specwright, the `.specwright/` folder, a skill or an
item ID (FEAT, TASK, AC). The kit never writes into an existing repository `AGENTS.md`: `init`
leaves it alone. A coding session gets its specification from its session prompt,
not from a pointer in the repository.
