# Foundation story (EPIC-000 / FEAT-000)

Every project keeps two fixed IDs for its repository foundation: **EPIC-000** "Project
foundation" and **FEAT-000** "Set up project foundation". Product epics start at EPIC-001 and
features at FEAT-001, whatever was reserved first. The foundation covers structure, format,
lint, tests with a coverage floor, one `make check` gate, CI, git hooks, `.gitignore`, a README
and `AGENTS.md` for coding agents. Every later task prompt relies on `make check` and
`AGENTS.md`.

## When (any depth)
- New repository: set the foundation up from scratch.
- Existing repository: `foundation.py analyze` lists what each code folder (or the repo) has and
  lacks among gate, format, lint, tests, ci, agents, hooks, ignore, readme. Offer only the
  missing pieces, as an update; never replace a working setup.
- `complete: true` → no EPIC-000 / FEAT-000 is created and nothing waits on it.
- After the stack step (locked, proposed or skipped). Offer it once; the owner may decline
  (`foundation.py set --decline`; sw-start stops offering it).

## One app or separate apps

Most projects are **one app**: one language and one framework at the repo root (a Next.js,
Django, Rails or Laravel app, one web app, one mobile app, a CLI). The foundation then has one
set of tools, one `make check` at the root and one `AGENTS.md`, and never splits the work into
"frontend" and "backend".

Use **separate apps** only when the user really has them, each in its own folder with its own
language or build (for example `api/` in Go and `web/` in TypeScript). Then each folder gets its
own commands and its own `AGENTS.md`, and the root `make check` runs them all.

`foundation.py questions` asks this first whenever the stack lists more than one layer, and
recommends one app unless the layers use different languages without a full-stack framework.
Save the answer with `foundation.py set --shape single|split`. Do not invent layers: a stack
entry exists for each app the user has, not for each part of one app.

## Confirm before writing
1. Show the missing pieces in plain words, one line each, with what each one gives (e.g. "CI:
   every push runs `make check`").
2. Ask which ones the user wants: all, some, or none. **Nothing is reserved, drafted or
   written before this answer.** A piece the user leaves out goes into the story's Out of
   scope with their reason.
3. Record their choice with the split decision (`--by human|agent|both` as everywhere; `agent`
   only when the user told you to decide).

## Explore before asking (runtime)
- Run `foundation.py analyze`: it names which of the gate, formatter, linter, tests, CI and
  AGENTS.md each code folder already has. The story adds only what is missing and never
  replaces a working setup.
- Read `stack.py show` and `foundation.py questions`; they prefill tool choices per layer.
- When web search is available, check the official docs of each proposed tool for its current
  stable release and recommended setup; mention a notable alternative in one line. Never pin a
  version from memory; the implementing agent pins current versions in the lockfiles.
- Ask the questions in one message (≤ 5, options, recommendations). Unanswered → unresolved;
  never replace existing tooling or invent a coverage floor. Continue only independent work.

## Steps
1. Only if the owner explicitly selects the displayed defaults: `foundation.py set --defaults`.
   Otherwise save only their choices with `set --layer <l> --build/--format/--lint/--test`,
   `--coverage N`, `--ci`, `--hooks`, `--ai-workflow AGENTS.md|none` per answer.
   Tooling lives in `stack.yaml` under `tooling`, outside the stack lock hash.
2. Reserve it with the owner's yes, on its own: `record.py accept-split --foundation`
   (optionally `--bo BO-NNN`). It creates EPIC-000 and FEAT-000; combining it with product
   items or another epic is refused, and a second foundation is refused.
3. `new_story.py --reserved FEAT-000`, set `links:`, then `foundation.py draft --feat FEAT-000`.
   It fills the story sections and writes reference files: `features/FEAT-000/foundation/Makefile`
   and `AGENTS.md`. It does not write `CLAUDE.md` or `GEMINI.md`.
4. Continue as any story: consumer checks, illustration check, hash, card, finish → review.

## Rust tooling

Rust profiles use Cargo, rustfmt and Clippy. Tests run through `cargo test`; the coverage
step uses `cargo-llvm-cov` and enforces the chosen line-coverage floor. The implementing
agent provisions rustfmt, Clippy, llvm-tools-preview and cargo-llvm-cov using reviewed
current tooling versions; generating the foundation story does not install them.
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

Java, TypeScript, Python, Go, Dart/Flutter, Rust and C# retain their presets.
Aliases include C++, cpp, C#, c-sharp, golang, JS and TS (case-insensitive).
JavaScript does not require TypeScript or a tsc check. Kotlin uses Kotlin-specific tasks.

These are foundation contracts, not tool installations or complete build configurations.
The implementing agent creates the referenced configuration before declaring the story done:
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

## What the story guarantees
`make setup | fmt | fmt-check | lint | typecheck | test | build | check`; coverage below the floor
fails; CI runs `make check` and blocks merges; `AGENTS.md` holds the working principles, the
locked stack, commands, structure, coding conventions, definition of done, and a two-line
pointer to `.specwright/index.md`; structure follows the stack convention.

## One root file, small nested files
The root `AGENTS.md` opens with four working principles, then the shared rules: stack, commands,
structure, coding conventions, definition of done, and the two-line pointer to
`.specwright/index.md`. That file is the document map. With one code layer the root file also
lists that language's rules. With several layers each layer folder gets its own `AGENTS.md`
holding only its commands, structure and language rules; nothing from the root is repeated there.
The generator does not write `CLAUDE.md`.

## Working principles in AGENTS.md
Written in our words, adapted from multica-ai/andrej-karpathy-skills (CLAUDE.md): think before
coding, simplicity first, surgical changes, goal-driven execution. Projects may replace those
sections with their own rules. The two specification lines stay:

- Read `.specwright/index.md` when you need a specification item, and follow that file.
- Do not edit those documents from a coding task. When code and a document disagree, stop and ask.
