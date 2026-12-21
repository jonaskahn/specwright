# Foundation feature (FEAT-000)

Every project keeps one fixed ID for its repository foundation: **FEAT-000** "Set up project
foundation", in group `foundation`, always first in the work order
(`work/foundation/FEAT-000/`). The app skeletons, reserved with it, take FEAT-001, FEAT-002 …
(`skeleton.md`); product features follow them. The foundation covers structure, format, lint,
tests with a coverage floor, one `make check` gate, `make dev` (the app in the dev
environment), optional end-to-end tests (`make e2e`), CI, git hooks, `.gitignore`, a README,
`AGENTS.md` and `docs/conventions/` for coding agents. A codebase with a user interface also
gets `DESIGN.md` with `docs/design/`: the UI design rules always, the screens only when the
user brought mockups (`design-docs.md`). Every later task prompt relies on `make check` and
`AGENTS.md`; the "see it now" step after a built feature relies on `make dev`.

The foundation holds the Dev line, never the BA line: business features are written, accepted
and given tasks whether or not FEAT-000 is accepted or built. Only the **plans** of business
features wait for it (`chain.md`; the deferred decision below holds plans only).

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
an acceptance criterion of the foundation feature (one sample flow), a Definition of done line in
`AGENTS.md`, and an `E2E:` line in every plan's Verify (`sw-forge/references/plan-detail.md`):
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
| agents | `AGENTS.md`, and `CLAUDE.md`, `GEMINI.md`, `.cursorrules`, Copilot instructions | add the Before writing code section and the guidelines source; remove an old lock hash, credit line or a pointer to the spec folder; link the conventions; carry over rules that only another file has |
| design | `DESIGN.md` and `docs/design/` through the design check; design facts in the code (Tailwind config, token files, Featurebook) | bring old component and screen files to the current sections, keeping every token, component and screen; or write the set from the values the code already defines |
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
AGENTS.md            guide: each app, its folder, stack, AGENTS.md, conventions, design;
                     the structure, shared commit rules, how the apps call each other
Makefile             runs every app's own Makefile (`$(MAKE) -C api check` ...)
docs/                the big picture shared by every app: overview.md, architecture.md,
                     integration.md (contracts), getting-started.md, deployment.md,
                     glossary.md, decisions/ (cross-app ADRs)
api/                 AGENTS.md (full rules for this app only, "Part of <name>" section),
                     Makefile, docs/architecture.md, docs/conventions/<lang|framework>.md
web/                 the same, plus DESIGN.md and docs/design/ when it draws a UI
```

The root guide holds no language or framework rule. Every app's rules, conventions and design
are its own, never copied from another app. An app's folder defaults to its layer name; save
another with `foundation.py set --layer backend --folder services/api` (`.` puts an
app at the root: its own rules then open the root `AGENTS.md`, under "Where these rules apply",
which stops them at the other app folders, and the guide follows). A folder that `.gitmodules`
declares is a git submodule: its `AGENTS.md` says it is its own repository, works when cloned
alone, and is committed inside itself first, then the parent records the new pointer.
`repo-check` and `design-check` read the guide, the shared docs and every app folder.

`foundation.py questions` asks this first whenever the stack lists more than one layer, and
recommends one app unless the layers use different languages without a full-stack framework.
Save the answer with `foundation.py set --shape single|split`. Do not invent layers: a stack
entry exists for each app the user has, not for each part of one app.

## Several projects (a program)

In a program every project has its own FEAT-000, and everything it sets up lands in that
project's code folder, never in the parent: `mobile/AGENTS.md`, `mobile/DESIGN.md`,
`mobile/docs/conventions/`, `mobile/docs/design/`, `mobile/docs/architecture.md`,
`mobile/Makefile`, its CI and hooks. The feature says so ("Where: every file lands in
`mobile/`"), and the plan's `Files:` paths start with that folder. Each project's `AGENTS.md`
gains a short "Part of <program>" section that points to the parent guide and the parent's
`docs/`, says its rules stop at its folder and, for a git submodule, that it stands alone.

The parent folder holds one file of its own: the **program map** `AGENTS.md`
(`foundation/program/AGENTS.md` beside each project's feature, `kitlib/program.py`): every
project with its folder, what it is built with and its own `AGENTS.md`, which project builds on
which, its conventions and design files, the shared commit rules and the rules for working
across them (one project at a time, contracts, each project's own gate). It holds no language
or framework rule. Beside it, `foundation/program/docs/` holds the parent's shared big-picture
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

**Who draws.** With a UI layer, also settle who draws the design system and the mockups
(`design-handoff.md`, Who draws): an installed design skill, design-engine suggested once when
none is installed, or `self`. Save it with `--design-skill <name>|self`. The foundation's
design system is then drawn by a design subagent (`design_handoff.py brief --mode system`).
A named skill keeps its library in its own format, so `design-check` checks only what
specwright relies on (`check_external`: tokens, confirmed, no spec IDs, the library inside
the folder).

- With at least one mockup or image (an asset, or an image file under `inputs/sources/`):
  AGENTS.md + DESIGN.md with screens written now, AGENTS.md + DESIGN.md with screens written
  per feature, AGENTS.md only, or none.
- With no picture: AGENTS.md + DESIGN.md with the design rules now and each screen written by
  its feature, AGENTS.md only, or none.

Save the answer with `--ai-workflow` and `--design foundation|per-feature|none`. **The decision
is always saved, `none` included**; a UI stack with no `design` in `stack.yaml` is undecided.
Pick `foundation` only when the mockups cover the confirmed features. When the spec lists
behaviours no mockup shows, pick `per-feature` and say why in the feature's Out of scope.
`per-feature` still writes `DESIGN.md` in the foundation: the design system (colours, type,
shapes, states, confirmation levels) from the confirmed experience rules and any mockups; a
value nothing proves stays `UNKNOWN` until the owner confirms it. `foundation.py analyze`
lists `design` as missing only for a UI codebase.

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
- Ask the questions with options and recommendations, at most five in one message: each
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
   `AGENTS.md` and a skeleton per language and framework under `docs/conventions/`
   (see "Agent files are written when the feature is implemented"). It does not write `CLAUDE.md` or `GEMINI.md`. With a design mode set, it
   also writes the `DESIGN.md` skeleton and copies the mockups (assets and source images) into
   `docs/design/screens/images/`; with a UI stack and no saved design decision it refuses.
   With `design_skill: self`, fill the set by `_shared/references/design-docs.md`. With a
   named design skill the draft writes no DESIGN.md: the skill makes the set
   (`design_handoff.py brief --mode system`, `_shared/references/design-handoff.md`). Either
   way, until `foundation.py design-check --feat FEAT-000` prints no findings.
4. Continue as any feature: consumer checks, illustration check, hash, card, finish → review.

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
chosen); coverage below the floor fails; CI runs `make check` (and `make e2e`) and blocks merges; `AGENTS.md` holds the working guidelines with
their source, the fixed stack, commands, structure, coding conventions and definition of done;
`docs/conventions/` holds one sourced file per language and framework; structure follows the
stack convention. With design
documents, `AGENTS.md` sends UI work to `DESIGN.md` first and the design set passes
`design-check`: complete, confirmed, and isolated from code.

## One root file, small nested files
The root `AGENTS.md` opens with the working guidelines, then **Before writing code**: read the
conventions file of the language and framework first (each is listed with its path), then the
six-step ladder that stops at the first option that fully works (need it at all → already in
the codebase → standard library or platform → an installed dependency → one readable line →
the minimum new code), the rules that make a small change complete (every caller, test and
fixture it breaks; a bug fixed once at its cause after finding every caller; moved code keeps
its checks; the edge-case-safe option between equals; one small test for new non-trivial
logic; delete before you add; nothing speculative), what is never cut (validation at trust
boundaries, error and data-loss handling, security, accessibility), and the closing one or two
lines on what was skipped and any risk. Then **Code describes itself**: no comment that explains
what the code does. Allowed are only a doc comment the linter or a published API requires, a
tool directive with its reason (`# noqa: E501 long URL`), a required safety note (`// SAFETY:` on
Rust `unsafe`, as clippy's `undocumented_unsafe_blocks` asks) and a license header; a deliberate
shortcut's limit goes in the commit body. Then **Replies**: result first, no ceremony, payload copied exactly, never a
dropped negation, full sentences for warnings, irreversible actions and questions; persisted
text keeps complete wording. Then the shared
rules: stack (no lock hash, no credit line), commands, **Commits** (Conventional Commits, why
over what, a body for breaking, security, migration and revert changes, no tool attribution
unless the project asks), structure, coding conventions, definition of done.
`foundation.py repo-check` fails when the section or a conventions path is missing. With
several apps the root file is the guide instead, and each app folder gets the full file for
its own stack only (One app or separate apps). The generator does not write `CLAUDE.md`.

## Agent files are written when the feature is implemented

`foundation.py draft` writes **reference** files beside the feature
(`work/foundation/FEAT-000/foundation/`). The real files are written by the coding agent, in
the repository, when it implements the task. Three rules are acceptance criteria of the
feature, so the tasks trace to them and the session prompt carries them:

1. **Working guidelines are read at that moment.** The top of `AGENTS.md` is the current text
   of the guidelines address, by default
   `https://raw.githubusercontent.com/multica-ai/andrej-karpathy-skills/refs/heads/main/CLAUDE.md`
   (think before coding, simplicity first, surgical changes, goal-driven execution). The
   agent fetches it, adapts the wording to this project (its commands, its gate), and keeps
   the line `Source: <address>` with the date read. The kit does not bundle the text. When the
   address cannot be read, use the four sections of the reference file and say so in the
   report. `foundation.py set --guidelines <https address>|none` changes or drops it.
2. **An existing `AGENTS.md` is merged, never replaced.** Read it first. Keep every rule it
   has; add only the sections it lacks; do not write the same rule twice. Where an existing
   rule and a new one disagree, change neither: show both to the owner and ask
   (`_shared/references/stop-and-ask.md`). An existing file under `docs/conventions/` keeps
   every rule no tool enforces; rule 3 says when it wins and when to ask.
3. **Conventions follow the project, then trusted sources.** One file per language and per
   framework of the stack: `docs/conventions/<language>.md`, `docs/conventions/<framework>.md`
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
   6. **Ask the owner only** when two project sources disagree, a project rule is unsafe or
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

`foundation.py repo-check --dir <repo>` passes before the task is done: `AGENTS.md` names its
guidelines source, every conventions file has sources and no `UNKNOWN`, holds at most 20 rules
in at most 120 lines, every rule has a source tag or an example, and no file names the
specification tool.

Tell the owner in the read-back which guidelines address and which conventions files the
foundation will write; they are defaults, not questions.

## Repository files stand alone

`AGENTS.md`, `docs/conventions/`, `DESIGN.md`, the Makefile, CI files and the README are the
product's own files. None of them names Specwright, the `.specwright/` folder, a skill or an
item ID (FEAT, TASK, AC). The kit never writes into an existing repository `AGENTS.md`: `init`
and `upgrade` leave it alone. A coding session gets its specification from its session prompt,
not from a pointer in the repository.
