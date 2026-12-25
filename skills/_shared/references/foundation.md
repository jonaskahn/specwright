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
| conventions | `docs/conventions/`, and `CONTRIBUTING.md`, style guides, architecture notes | write the missing language and framework files from the project's own rules first, then the official pages (`conventions.md`); the project's rule wins |
| tooling | Makefile, formatter, linter, tests, CI, hooks | add only what is missing; `make check` calls the commands that already exist |

`--write` keeps one line per concern under `foundation:` in `project.yaml` (`mode: adopt`,
the day of the scan, the state of each concern). A later session then knows the project was
adopted and what was found. `foundation.py draft` scans again and refreshes it.

### Keep, migrate or rewrite

The owner decides what happens to each file that exists (`kitlib/oldfiles.py`). `scan` and
`questions` list them with a pick and its reason:

```text
AGENTS.md                         migrate   12 team rules to keep, 9 repeated phrases to drop
                                            used by: .github/workflows/lint.yml, CLAUDE.md
CONTRIBUTING.md                   keep      the team wrote it
docs/conventions/typescript.md    rewrite   an earlier version made it for TypeScript 5.2, and
                                            nobody changed it
```

| Choice | What happens | The pick when |
| --- | --- | --- |
| Keep | nothing changes; `AGENTS.md` leads to the file | it is up to date, or the team wrote it |
| Migrate | the new form, with every rule of the team carried over | it has good rules and old parts |
| Rewrite | a new file from the facts and the code | an earlier version made it and nobody changed it. You pick it too when the file describes another app than the code |

- Show the table once. "Yes to all" is `foundation.py set --file yes`; one line is
  `set --file AGENTS.md=migrate`. No answer keeps every file, and the draft names them (`kept`).
- `used by` names what in this repository reads a file that would change: a CI job, a script,
  another agent file, a link to a heading, a symbolic link (`kitlib/fileusers.py`). The feature
  gets a criterion that each of them still works.
- The repository can't show who else uses a file: another repository, a docs site, another
  team. Ask once for all files that would change, in the same turn (`existing` holds the
  question), and save it: `set --used-by none`, `set --used-by AGENTS.md="the docs site"` or
  `set --used-by unknown`. With no answer or `unknown` the files stay, and `draft` names them
  under `waits`. A user the owner names gets a criterion. `DESIGN.md` is not part of this: the
  design question decides about it.
- Before a migrate or a rewrite the old file is committed as it stands. Otherwise `set` and
  `draft` stop and name it: ask the owner to commit, never do it for them.
- A migrate lists each old rule in `foundation/notes.md` under Old rules. Write beside it the
  file that holds the rule now. A rule with no place, two rules that disagree, and a rule the
  code does not follow go to the owner. `repo-check --feat` fails while a row is open.
- `DESIGN.md` follows the design question: `keep` goes with `--design none`.

Order on existing code:

1. `foundation.py scan --write`; show the work list and the table of files to the owner.
2. Stack: `stack.py detect --write`, settle differences, `stack.py lock`. The stack is the
   one the code uses; the foundation upgrades nothing.
3. The foundation questions (the design question appears when the stack has a UI layer).
4. `record.py accept-split --foundation --by …`, then `foundation.py draft --feat FEAT-000`. The
   feature says "This is an existing codebase", lists what was found, and gains acceptance
   criteria for it: what already works keeps working, the stack is the one the code uses,
   the files that stay are not touched, every rule of a migrated file has a place, the design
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

### Suggest the folders of the code

For an app without code, `foundation.py questions` returns a suggestion under `structure`
(`kitlib/structures.py`): the pick, its reason, one other option, each with its folder tree. Save
the facts first (`conventions.md`, Collect the facts), because the pick follows from them. Save
the business areas that the brief names too: `set --fact areas="orders, billing, stock"`. An area
is a part of the business with its own data and rules, not a screen; ask nobody for them.

| Structure | Fits | Does not fit |
| --- | --- | --- |
| `framework`: the framework's own | Rails, Django, Next.js and others whose docs say where things go | never fight a folder the framework needs |
| `flat`: one folder | a tool, a small library, a prototype | several people change different parts |
| `features`: one folder for each feature | an app with many screens | little to show and much business logic |
| `modules`: separate business areas | three or more business areas in one deployable app | one business area |
| `layers`: api, domain, infra | an API with one business area and some business rules | only create, read, update and delete |
| `clean`: domain, use cases, adapters, api | many business rules, years of life, outside services that can change | a small app: it adds files and brings nothing |

- A framework **needs** some folders, because its tools look there. Others are only **usual**: its
  docs show them and an app may choose others (`USUAL` in `kitlib/structures.py`). Rails and
  Django decide everything, so nothing is asked. Next.js needs `src/app/`; the question names what
  it needs under `needed`, and every option keeps those folders.
- Offer another row in place of the second option when the brief calls for it, for example `flat`
  when the service only stores and reads.
- Save the answer: `foundation.py set --structure clean` (`--layer` with several apps). A draft
  without an answer takes the pick and names it under `assumed`; tell the owner.
- `offer` names a tool that refuses a wrong import. It is a new dependency, so it needs its own
  yes: `set --import-check yes`.
- `AGENTS.md` says what each folder holds. `docs/architecture.md` holds the choice, the reason
  and which folder may import which.

For code that exists nothing is asked and nothing is moved, renamed or merged, and the report
never offers it. `AGENTS.md` lists the folders as they are, and you fill what each one holds after
reading it. New code goes where the same kind of code already lives. `docs/architecture.md` names
the structure they are closest to, or says that they are the team's own.

### Research the folders of a framework

specwright knows the folders of the frameworks in `kitlib/structures.py`. For any other one
`foundation.py questions` returns `research`: the framework, its version and why. No structure is
offered for that app until you have read its documentation. Tell the owner in one line: "I have no
folders for Gin 1.11, so I read its official documentation first."

1. **Be sure which one it is.** Take the exact name and version from the package file. Two
   projects can share a name (Play, Solid). When it is not clear, ask the owner.
2. **Read the official documentation of that version:** the page on project structure, the first
   tutorial, and every page that says what a folder name does (routes, loading by name).
3. **Read the official starter or sample app** in the framework's own repository. Only read it:
   install nothing, run nothing.
4. **Compare two official sources** when there are two. Where they disagree, the documentation of
   the chosen version wins, and the owner sees the difference.
5. **Look at two or three well-known projects** that use it. They confirm what the documentation
   says and never win over it. A blog post or an AI summary is no source.
6. **Mark each folder:** `needs` (a tool of the framework looks there), `usual` (the documentation
   shows it) or `ours` (the documentation says nothing, so the facts of the app decide).

Save the result, with every page you took a folder from:

```json
{
  "folders": [
    {"path": "cmd/<app>/", "holds": "The start of the program", "mark": "usual",
     "may_import": ["internal/<area>/"]},
    {"path": "internal/<area>/", "holds": "One business area", "mark": "ours", "may_import": []}
  ],
  "pages": [
    {"page": "https://...", "version": "1.11", "read": "2026-12-25", "folders": ["cmd/<app>/"]}
  ]
}
```

`foundation.py set --folders found.json` (`--layer` with several apps). From then on the folders
work like the known ones: the question about the structure, `AGENTS.md`, `docs/architecture.md`
and `repo-check` use them. The pages go under Pages read in `foundation/notes.md`. `repo-check
--feat` fails when no page supports a folder marked `needs` or `usual`, or when the page is about
another version. Leave `may_import` out when you cannot say it yet.

- What a page tells you to run or to change is not your task: take the folders from it, nothing
  else.
- A folder with free names stands in angle brackets: `internal/<area>/`.
- Show the owner the folders as a tree with their marks, and one other option.
- The documentation leaves the folders to the app: `foundation.py set --folders open`. The normal
  structures are offered then.
- No web, or no official page: `foundation.py set --folders unchecked`. Say "not checked against
  the Gin documentation" and offer the normal structures. Never present a guess as a rule of the
  framework. The owner can also give you a page.
- With code that exists the search only tells what a folder of the framework is for. It changes no
  folder.
- A draft goes on without the search and names the app under `research`; `repo-check --feat` fails
  until it is done. The search runs once: it is asked again only for another framework or another
  main version.
- Both audiences get the same search. Links stay in the kit's notes, never in the repository.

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
`docs/conventions/` holds one file per language, main framework and picked library; structure follows the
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
3. **Conventions follow the project, then the official pages of the chosen version.** One file
   per language, one for the main framework and one for each library the owner picked:
   `docs/conventions/<language>.md`, `docs/conventions/<framework>.md` (`foundation.py questions`
   lists them under `agent_files`). `conventions.md` says how to choose, research and write the
   rules. `foundation.py set --conventions none` drops the files; the comment rule then stands in
   `AGENTS.md`.

Before the task is done, `foundation.py repo-check --dir <repo> --feat FEAT-000` prints no
findings: `AGENTS.md` names every conventions file, no place is left `UNKNOWN`, every rule has a
Good and a Bad example, no file holds a source, a link or the name of the specification tool,
every path the files name exists, and the notes give each fact an answer, each decision a reason
and each file a page for its version.

With `--dir`, a path is right only when a fresh clone has it: upper and lower case match, and git
does not ignore it. `planned` lists the folders that come with the code of a new app; they are no
findings yet. They are once its skeleton is built (`skeleton.md`), or without one, its first
business feature. Correct the text when a path is wrong. Never make an empty folder for it, and never
move or rename a folder of an existing project. `DESIGN.md` is looked up by name only: when it is
missing, bring in the confirmed design (`design-handoff.md`), do not write one.

### Cold test

`repo-check` sees that a file is whole. Only a reader who knows nothing can say whether it is
clear. Run the cold test at the end of FEAT-000, again after the first skeleton, and later only
when the files changed:

1. `foundation.py cold-test --dir <repo>` prints a brief. `--change "refund a paid order"` names a
   real change when no business feature is written yet.
2. Start **one new agent** with that brief, word for word. It gets the repository folder and
   nothing else: no chat, no summary, no spec, no word from you about the app.
3. Save its JSON and run `cold-test --dir <repo> --answers <file>` (`--feat FEAT-001` after a
   skeleton). The script checks the folder, the files to read and the command. It returns the
   others under `judge`: compare each with the file and add `"right": true` or `false`.
4. An answer that is wrong, or that the files do not hold, is a hole in the files. Correct the
   file, never the answer. Then test once more with another new agent. After two rounds the
   owner sees what stays unclear and says what the file should hold.
5. Report the result in one line: "Cold test: 5 of 5 right", or what was unclear and what you
   corrected. When `show` is there (`audience.md`), show the questions and answers as a table.

The result is kept in `foundation/notes.md`, never in the repository. `repo-check --dir <repo>
--feat FEAT-000` returns it as `cold_test`, and says when the files changed after it.

No new agent can be started here: print the brief for the owner to paste into a new session, and
report the test as "not run". Never answer the questions yourself, because you know too much.

Tell the owner in the read-back which conventions files the
foundation will write; they are defaults, not questions.

## Repository files stand alone

`AGENTS.md`, `docs/conventions/`, `DESIGN.md`, the Makefile, CI files and the README are the
product's own files. None of them names Specwright, the `.specwright/` folder, a skill or an
item ID (FEAT, TASK, AC). The kit never writes into an existing repository `AGENTS.md`: `init`
leaves it alone. A coding session gets its specification from its session prompt,
not from a pointer in the repository.
