"""Project foundation: the first feature of a new codebase (structure, format, lint, tests with
coverage, one `make check` gate, CI, and an AI workflow file for coding agents).

Tooling choices are asked at runtime, prefilled from the stack, and saved in `stack.yaml` under
`tooling`. Defaults are well-known, widely used tools; versions are never pinned here: the
implementing agent pins current stable versions from official docs when it sets them up.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import runapp

# Per language: options per concern, first option is the default.
CATALOG: dict[str, dict[str, Any]] = {
    "java": {
        "build": ["maven", "gradle"],
        "format": ["spotless (google-java-format)", "spotless (palantir-java-format)"],
        "lint": ["checkstyle + spotbugs", "checkstyle", "errorprone"],
        "test": ["junit5 + jacoco", "junit5 + jacoco + testcontainers"],
        "cmd": {
            "maven": {
                "setup": "./mvnw -q -DskipTests install",
                "fmt": "./mvnw -q spotless:apply",
                "fmt-check": "./mvnw -q spotless:check",
                "lint": "./mvnw -q checkstyle:check spotbugs:check",
                "test": "./mvnw -q verify",
                "build": "./mvnw -q -DskipTests package",
                "coverage-report": "target/site/jacoco/index.html",
            },
            "gradle": {
                "setup": "./gradlew --quiet build -x test",
                "fmt": "./gradlew --quiet spotlessApply",
                "fmt-check": "./gradlew --quiet spotlessCheck",
                "lint": "./gradlew --quiet checkstyleMain spotbugsMain",
                "test": "./gradlew --quiet test jacocoTestCoverageVerification",
                "build": "./gradlew --quiet assemble",
                "coverage-report": "build/reports/jacoco/test/html/index.html",
            },
        },
        "structure": "src/main/java/<group>/<app>/{api,domain,infra}, src/test/java mirrors main",
    },
    "kotlin": {
        "build": ["gradle"],
        "format": ["spotless (ktlint)"],
        "lint": ["detekt"],
        "test": ["junit5 + kover"],
        "cmd": {
            "gradle": {
                "setup": "./gradlew --quiet dependencies",
                "fmt": "./gradlew --quiet spotlessApply",
                "fmt-check": "./gradlew --quiet spotlessCheck",
                "lint": "./gradlew --quiet detekt",
                "typecheck": "./gradlew --quiet compileKotlin compileTestKotlin",
                "test": "./gradlew --quiet test koverVerify",
                "build": "./gradlew --quiet assemble",
                "coverage-report": "build/reports/kover/html/index.html",
            }
        },
        "structure": "src/main/kotlin/<package>, src/test/kotlin mirrors main",
    },
    "typescript": {
        "build": ["pnpm", "npm"],
        "format": ["prettier", "biome"],
        "lint": ["eslint (typescript-eslint)", "biome"],
        "test": ["vitest + v8 coverage", "jest + istanbul"],
        "cmd": {
            "pnpm": {
                "setup": "pnpm install --frozen-lockfile",
                "fmt": "pnpm exec prettier --write .",
                "fmt-check": "pnpm exec prettier --check .",
                "lint": "pnpm exec eslint . --max-warnings 0",
                "typecheck": "pnpm exec tsc --noEmit",
                "test": "pnpm exec vitest run --coverage",
                "build": "pnpm build",
                "coverage-report": "coverage/index.html",
            },
            "npm": {
                "setup": "npm ci",
                "fmt": "npx prettier --write .",
                "fmt-check": "npx prettier --check .",
                "lint": "npx eslint . --max-warnings 0",
                "typecheck": "npx tsc --noEmit",
                "test": "npx vitest run --coverage",
                "build": "npm run build",
                "coverage-report": "coverage/index.html",
            },
        },
        "structure": "src/{app,features/<name>,shared}, tests beside code as *.test.ts",
    },
    "javascript": {
        "build": ["npm", "pnpm"],
        "format": ["prettier"],
        "lint": ["eslint"],
        "test": ["vitest + v8 coverage"],
        "cmd": {
            "npm": {
                "setup": "npm ci",
                "fmt": "npm exec -- prettier --write .",
                "fmt-check": "npm exec -- prettier --check .",
                "lint": "npm exec -- eslint . --max-warnings 0",
                "test": "npm exec -- vitest run --coverage",
                "build": "npm run build",
                "coverage-report": "coverage/index.html",
            },
            "pnpm": {
                "setup": "pnpm install --frozen-lockfile",
                "fmt": "pnpm exec prettier --write .",
                "fmt-check": "pnpm exec prettier --check .",
                "lint": "pnpm exec eslint . --max-warnings 0",
                "test": "pnpm exec vitest run --coverage",
                "build": "pnpm build",
                "coverage-report": "coverage/index.html",
            },
        },
        "structure": "src/{app,features,shared}, tests beside code as *.test.js",
    },
    "python": {
        "build": ["uv", "pip"],
        "format": ["ruff format"],
        "lint": ["ruff + mypy", "ruff"],
        "test": ["pytest + pytest-cov"],
        "cmd": {
            "uv": {
                "setup": "uv sync --frozen",
                "fmt": "uv run ruff format .",
                "fmt-check": "uv run ruff format --check .",
                "lint": "uv run ruff check .",
                "typecheck": "uv run mypy src",
                "test": "uv run pytest --cov=src --cov-report=term-missing --cov-report=html",
                "build": "uv build",
                "coverage-report": "htmlcov/index.html",
            },
            "pip": {
                "setup": "python -m pip install -r requirements-dev.txt",
                "fmt": "ruff format .",
                "fmt-check": "ruff format --check .",
                "lint": "ruff check .",
                "typecheck": "mypy src",
                "test": "pytest --cov=src --cov-report=term-missing --cov-report=html",
                "build": "python -m build",
                "coverage-report": "htmlcov/index.html",
            },
        },
        "structure": "src/<package>/{api,domain,infra}, tests/ mirrors src",
    },
    "go": {
        "build": ["go"],
        "format": ["gofmt + goimports"],
        "lint": ["golangci-lint"],
        "test": ["go test + cover"],
        "cmd": {
            "go": {
                "setup": "go mod download",
                "fmt": "gofmt -w . && goimports -w .",
                "fmt-check": 'test -z "$$(gofmt -l .)"',
                "lint": "golangci-lint run",
                "test": "go test ./... -coverprofile=coverage.out",
                "build": "go build ./...",
                "coverage-report": "coverage.out",
            }
        },
        "structure": "cmd/<app>, internal/{api,domain,infra}, tests beside code as *_test.go",
    },
    "dart": {
        "build": ["flutter"],
        "format": ["dart format"],
        "lint": ["flutter analyze (flutter_lints)", "flutter analyze (very_good_analysis)"],
        "test": ["flutter test --coverage"],
        "cmd": {
            "flutter": {
                "setup": "flutter pub get",
                "fmt": "dart format .",
                "fmt-check": "dart format --output=none --set-exit-if-changed .",
                "lint": "flutter analyze --fatal-infos",
                "test": "flutter test --coverage",
                "build": "flutter build apk --debug",
                "coverage-report": "coverage/lcov.info",
            }
        },
        "structure": "lib/{app,features/<name>,shared}, test/ mirrors lib",
    },
    "rust": {
        "build": ["cargo"],
        "format": ["rustfmt"],
        "lint": ["clippy"],
        "test": ["cargo test + cargo-llvm-cov", "cargo test"],
        "cmd": {
            "cargo": {
                # The coverage tool is not in the lockfile: install it when it is missing.
                "setup": (
                    "cargo fetch --locked && "
                    "(! command -v rustup >/dev/null || rustup component add llvm-tools-preview) "
                    "&& (cargo llvm-cov --version >/dev/null 2>&1 "
                    "|| cargo install cargo-llvm-cov --locked)"
                ),
                "fmt": "cargo fmt --all",
                "fmt-check": "cargo fmt --all -- --check",
                "lint": "cargo clippy --workspace --all-targets --locked -- -D warnings",
                "typecheck": "cargo check --workspace --all-targets --locked",
                # llvm-cov runs the tests itself but skips doctests on stable; `--doc` fails
                # without a library target, so it runs only when there is one.
                "test": (
                    "cargo llvm-cov --workspace --locked --fail-under-lines {coverage} && "
                    "(! cargo metadata --no-deps --format-version 1 --locked "
                    "| grep -q '\"doctest\":true' || cargo test --workspace --locked --doc)"
                ),
                "build": "cargo build --workspace --release --locked",
                "coverage-report": "target/llvm-cov/html/index.html (cargo llvm-cov --html)",
            }
        },
        "structure": (
            "Cargo.toml workspace, src/ or crates/<name>/src/, tests/ for integration tests"
        ),
    },
    "c": {
        "build": ["cmake"],
        "format": ["clang-format"],
        "lint": ["clang-tidy"],
        "test": ["ctest + gcovr"],
        "cmd": {
            "cmake": {
                "setup": "cmake --preset dev",
                "fmt": "cmake --build --preset dev --target format",
                "fmt-check": "cmake --build --preset dev --target format-check",
                "lint": "cmake --build --preset dev --target lint",
                "typecheck": "cmake --build --preset dev",
                "test": (
                    "cmake --preset coverage && cmake --build --preset coverage && "
                    "ctest --preset coverage && "
                    "gcovr --root . --filter src/ --filter include/ "
                    "--fail-under-line {coverage} --html-details coverage.html"
                ),
                "build": "cmake --preset release && cmake --build --preset release",
                "coverage-report": "coverage.html",
            }
        },
        "structure": "CMakeLists.txt, CMakePresets.json, src/, include/, tests/",
    },
    "cpp": {"alias": "c"},
    "php": {
        "build": ["composer"],
        "format": ["php-cs-fixer"],
        "lint": ["phpstan"],
        "test": ["phpunit + coverage"],
        "cmd": {
            "composer": {
                "setup": "composer install --no-interaction --prefer-dist",
                "fmt": "vendor/bin/php-cs-fixer fix",
                "fmt-check": "vendor/bin/php-cs-fixer fix --dry-run --diff",
                "lint": "vendor/bin/phpstan analyse --no-progress",
                "test": "composer run test:coverage",
                "build": "composer validate --strict && composer dump-autoload --optimize",
                "coverage-report": "coverage/index.html",
            }
        },
        "structure": "composer.json, src/, tests/, phpunit.xml",
    },
    "ruby": {
        "build": ["bundler"],
        "format": ["rubocop"],
        "lint": ["rubocop"],
        "test": ["rspec + simplecov"],
        "cmd": {
            "bundler": {
                "setup": "bundle install",
                "fmt": "bundle exec rubocop --autocorrect",
                "fmt-check": "bundle exec rubocop --only Layout",
                "lint": "bundle exec rubocop",
                "test": "bundle exec rspec",
                "build": "bundle exec rake build",
                "coverage-report": "coverage/index.html",
            }
        },
        "structure": "Gemfile, lib/<package>/, spec/ mirrors lib",
    },
    "swift": {
        "build": ["swiftpm"],
        "format": ["swift-format"],
        "lint": ["swiftlint"],
        "test": ["swift test + llvm-cov"],
        "cmd": {
            "swiftpm": {
                "setup": "swift package resolve",
                "fmt": "swift format --in-place --recursive Sources Tests",
                "fmt-check": "swift format lint --strict --recursive Sources Tests",
                "lint": "swiftlint lint --strict",
                "typecheck": "swift build --build-tests",
                "test": "swift test --enable-code-coverage && make coverage-check",
                "build": "swift build --configuration release",
                "coverage-report": ".build/debug/codecov/ (coverage-check exports reports)",
            }
        },
        "structure": "Package.swift, Sources/<Target>/, Tests/<Target>Tests/",
    },
    "csharp": {
        "build": ["dotnet"],
        "format": ["dotnet format"],
        "lint": ["roslyn analyzers (warnings as errors)"],
        "test": ["xunit + coverlet"],
        "cmd": {
            "dotnet": {
                "setup": "dotnet restore",
                "fmt": "dotnet format",
                "fmt-check": "dotnet format --verify-no-changes",
                "lint": "dotnet build -warnaserror --no-restore",
                "test": 'dotnet test --collect:"XPlat Code Coverage"',
                "build": "dotnet build -c Release",
                "coverage-report": "TestResults/**/coverage.cobertura.xml",
            }
        },
        "structure": "src/<App>.{Api,Domain,Infrastructure}, tests/<App>.*.Tests",
    },
}
COMMON = {
    "coverage": ["80", "70", "90"],
    "ci": ["github-actions", "gitlab-ci", "none"],
    "hooks": ["pre-commit (fmt-check + lint)", "none"],
    "ai_workflow": ["AGENTS.md", "none"],
}
# The working guidelines every AGENTS.md opens with. The text is not bundled: the coding
# agent reads this address when it writes or merges AGENTS.md, so the repository gets the
# current version. `foundation.py set --guidelines <url>|none` changes or drops it.
GUIDELINES_URL = (
    "https://raw.githubusercontent.com/multica-ai/andrej-karpathy-skills/refs/heads/main/CLAUDE.md"
)
CONVENTIONS_DIR = "docs/conventions"
# The ladder a coding agent climbs before it writes anything new; it stops at the first step
# that fully works.
BEFORE_CODE = (
    "Does this need to exist at all?",
    "Is it already in this codebase (a helper, a component, a pattern)?",
    "Does the standard library or the platform already do it?",
    "Can an already-installed dependency solve it?",
    "Can it be written as a single readable line?",
    "Write only the minimum new code needed.",
)
# Lazy about the solution, never about the change: what a small change still has to finish.
CHANGE_RULES = (
    "Finish the change: every caller, test, fixture and config it breaks moves with it.",
    "A bug: find every caller of the code first, then fix the cause once, where it is shared.",
    "Code you move or merge keeps its checks and its error handling.",
    "Two options of the same size: take the one that holds on the edge cases.",
    "New logic with a branch, a loop, a parser, money or security gets one small test.",
    "Delete before you add. Keep the codebase's layers, interfaces and names.",
    "No wrapper, option, config or 'for later' code nobody asked for. Keep values in the form "
    "the platform gives them.",
)
# Code carries its own meaning; a comment that explains it is a sign the name or the shape is
# not clear yet. Only comments a tool, an API, a safety rule or the license needs stay.
CODE_SPEAKS = (
    "Write no comment that explains what the code does. Names, types and small functions say "
    "that; a test says why it matters.",
    "Allowed: a doc comment the linter or a published API requires; a tool directive with its "
    "reason (`# noqa: E501 long URL`, `// eslint-disable-next-line no-console -- CLI output`); "
    "a required safety note (`// SAFETY:` on each Rust `unsafe` block, as clippy's "
    "`undocumented_unsafe_blocks` asks); a license header.",
    "A deliberate shortcut and its limit go in the commit message body, never in a comment.",
)
# How a coding agent talks in chat: result first, nothing that is not information, and the
# exact text of anything a reader may paste. Files and messages that persist keep full wording.
REPLY_RULES = (
    "Lead with the result or the answer. Then the reason, then the next step.",
    "No greeting, no restating the request, no closing offer of more help.",
    "Short words, one idea per sentence. Drop an article only when the sentence still reads "
    "in one pass; never drop not, never, no, only or except.",
    "Copy code, commands, paths, numbers and error lines exactly. Quote the shortest error "
    "line that decides the issue.",
    "Show a code change as the changed lines with one or two lines around them, unless the "
    "file is new or most of it changed.",
    "Use full sentences for a security warning, an action that cannot be undone, steps whose "
    "order matters, and every question or option put to the person.",
    "This brevity is for chat only. Code, commit messages, docs and tickets keep complete wording.",
)
# Conventional Commits, written for the reader of `git log` a year from now.
COMMIT_RULES = (
    "Subject: `<type>(<scope>): <summary>` (Conventional Commits; the scope is optional). "
    "Types: feat, fix, refactor, perf, docs, test, chore, build, ci, style, revert.",
    "The summary is imperative (`add`, not `added`), about 50 characters, never over 72, "
    "with no trailing period.",
    "The diff shows what changed; the message says why. No `this commit`, no `I` or `we`.",
    "Add a body only when the subject is not enough: the reason, a migration, a deliberate "
    "shortcut and its limit, a linked issue. "
    "Wrap it at 72 characters, use `-` bullets, put issue references last (`Closes #42`).",
    "Always add a body for a breaking change (`!` after the type and a `BREAKING CHANGE:` "
    "footer), a security fix, a data migration or a revert.",
    "No tool or AI attribution and no emoji, unless this project's own rules ask for them.",
)
# A conventions file stays short enough to read before every change.
CONVENTION_MAX_RULES = 20
CONVENTION_MAX_LINES = 120
# Words no file written for the product repository may contain: those files stand alone.
TOOL_WORDS = re.compile(r"specwright|\bsw-(?:start|craft|forge|ship|view)\b", re.I)


# Per language: the few rules that differ from the shared rules. Kept short on purpose; a rule a
# formatter or linter already enforces is not repeated here.
CLEAN_CODE: dict[str, list[str]] = {
    "java": [
        "Prefer immutable types (records, final fields); no null returns where Optional fits.",
        "Constructor injection only; no static mutable state.",
        "Throw specific exceptions; never catch Exception to hide a failure.",
    ],
    "kotlin": [
        "Prefer val and immutable collections; avoid !! outside tests.",
        "Model states with sealed types, not flags and nulls.",
        "Keep coroutines structured; never use GlobalScope.",
    ],
    "typescript": [
        "Enable strict mode; no `any`; narrow unknown input at the boundary.",
        "Prefer small pure functions and named exports; no default exports.",
        "Handle every promise; no floating promises.",
    ],
    "javascript": [
        "Use const and let, strict equality, and named exports.",
        "Handle every promise; no floating promises.",
        "Validate input at the boundary; keep functions small and pure where possible.",
    ],
    "python": [
        "Type-annotate public functions; keep modules small with one purpose.",
        "Raise specific exceptions; never use a bare except.",
        "Prefer dataclasses and pure functions; no mutable default arguments.",
    ],
    "go": [
        "Return errors and wrap them with context; no panics for expected failures.",
        "Accept interfaces, return concrete types; keep interfaces small.",
        "Pass context.Context first; no package-level mutable state.",
    ],
    "dart": [
        "Prefer const constructors and immutable models.",
        "Keep widgets small; move logic out of build methods.",
        "Await every Future or mark it unawaited on purpose.",
    ],
    "rust": [
        "Return Result and use `?`; no unwrap or expect outside tests.",
        "Prefer borrowing over cloning; avoid `unsafe`, and give each block a `// SAFETY:` note.",
        "Derive and implement standard traits instead of ad hoc helpers.",
    ],
    "c": [
        "Check every return value and allocation; free what you allocate in one place.",
        "Keep functions short; no global mutable state.",
        "Compile with warnings as errors.",
    ],
    "php": [
        "Declare strict_types in every file and type every parameter and return.",
        "Constructor injection only; no static helpers with state.",
        "Throw specific exceptions; never suppress errors with @.",
    ],
    "ruby": [
        "Keep methods short and objects single-purpose.",
        "Rescue specific errors only; never a bare rescue.",
        "Prefer plain objects and explicit dependencies over metaprogramming.",
    ],
    "swift": [
        "Prefer structs and let; avoid force unwraps outside tests.",
        "Model failure with throws and Result, not optionals alone.",
        "Keep types small; mark classes final unless designed for subclassing.",
    ],
    "csharp": [
        "Enable nullable reference types and treat warnings as errors.",
        "Constructor injection only; async all the way, no .Result or .Wait().",
        "Throw specific exceptions; never swallow them.",
    ],
}
SHARED_CLEAN_CODE = [
    "Name things for what they mean; a function does one thing and fits on a screen.",
    "No duplicated logic: extract it the second time it is needed, not before.",
    "No dead code, commented-out code or unused dependencies.",
    "Handle errors at the boundary with a clear message; never swallow them.",
    "No comment that says what the code does (see Code describes itself).",
]


def clean_code(language: str) -> list[str]:
    """The language's own rules; a language without an entry has none beyond the shared ones."""
    return CLEAN_CODE.get(language, [])


def language_of(profile: dict[str, Any] | None, layer: str) -> str | None:
    values = ((profile or {}).get("layers") or {}).get(layer) or {}
    lang = str(values.get("language") or "").strip().lower()
    lang = {
        "c#": "csharp",
        "c++": "cpp",
        "golang": "go",
        "js": "javascript",
        "ts": "typescript",
        "c-sharp": "csharp",
    }.get(lang, lang)
    if not lang and values.get("framework") == "flutter":
        lang = "dart"
    entry = CATALOG.get(lang)
    if entry and "alias" in entry:
        return entry["alias"]
    return lang if lang in CATALOG else None


def code_layers(profile: dict[str, Any] | None) -> list[str]:
    return [k for k in ("backend", "frontend", "mobile") if language_of(profile, k)]


# Frameworks that are a whole app on their own (UI and server in one codebase).
FULL_STACK = {
    "next",
    "nuxt",
    "svelte",
    "sveltekit",
    "remix",
    "astro",
    "rails",
    "django",
    "laravel",
    "phoenix",
    "flutter",
    "react-native",
}
SHAPES = ("single", "split")
FORMAT_NOTE = "DESIGN.md format, google-labs-code/design.md alpha"


def _framework(profile: dict[str, Any] | None, layer: str) -> str:
    values = ((profile or {}).get("layers") or {}).get(layer) or {}
    return str(values.get("framework") or "").strip().lower()


def suggested_shape(profile: dict[str, Any] | None) -> str:
    """`single` (one app at the repo root) unless the stack clearly has separate apps.

    One code layer, one language across layers, or a full-stack framework means one app; two
    layers with different languages and no full-stack framework suggests separate apps.
    """
    layers = code_layers(profile)
    if len(layers) <= 1:
        return "single"
    if any(_framework(profile, k) in FULL_STACK for k in layers):
        return "single"
    if len({language_of(profile, k) for k in layers}) == 1:
        return "single"
    return "split"


def primary_layer(profile: dict[str, Any] | None) -> str | None:
    """The layer that stands for the whole app when the shape is single."""
    layers = code_layers(profile)
    for layer in layers:
        if _framework(profile, layer) in FULL_STACK:
            return layer
    return layers[0] if layers else None


def layer_folder(tooling: dict[str, Any] | None, layer: str) -> str:
    """The folder a layer's app lives in, relative to the repository: the owner's choice
    (`tooling.folders`), else the layer's own name. `.` is the repository root."""
    folder = str(((tooling or {}).get("folders") or {}).get(layer) or layer)
    folder = folder.replace("\\", "/").strip().strip("/")
    return folder or "."


def sub_projects(tooling: dict[str, Any] | None) -> list[str]:
    """The layers that are sub-projects of their own: every layer when there are several."""
    layers = list((tooling or {}).get("layers") or {})
    return layers if len(layers) > 1 else []


def sub_tooling(tooling: dict[str, Any], layer: str) -> dict[str, Any]:
    """The tooling of one sub-project: its own layer, its own dev command and its e2e tests."""
    out = {k: v for k, v in tooling.items() if k not in ("layers", "folders", "run", "e2e")}
    out["layers"] = {layer: dict((tooling.get("layers") or {}).get(layer) or {})}
    run = tooling.get("run") or {}
    per_layer = run.get("layers") or {}
    command = per_layer.get(layer) or (run.get("dev") if not per_layer else None)
    out["run"] = {"dev": command, **({"url": run["url"]} if run.get("url") else {})}
    if not command:
        out["run"].pop("dev")
    e2e = e2e_of(tooling)
    if e2e and (e2e.get("layer") in (None, layer)):
        out["e2e"] = {k: v for k, v in e2e.items() if k != "layer"}
    else:
        out["e2e"] = "none"
    return out


AGENT_FILES_DESIGN_RULES_ONLY = [
    "AGENTS.md + DESIGN.md: the design rules now, each screen written by its feature",
    "AGENTS.md only",
    "none",
]
AGENT_FILES_WITH_DESIGN = [
    "AGENTS.md + DESIGN.md, screens written now from the mockups",
    "AGENTS.md + DESIGN.md, screens written later by each feature",
    "AGENTS.md only",
    "none",
]


def decision(tooling: dict[str, Any] | None) -> str:
    """Where the owner's foundation decision stands, from stack.yaml `tooling`.

    `declined`  never offer it again in this scope.
    `deferred`  the owner chose not to decide at sw-start or sw-craft; sw-forge asks before it
                plans the first feature that writes code.
    `chosen`    tooling answers are saved; the feature is reserved and drafted in sw-craft.
    `open`      nothing decided yet.
    """
    tooling = tooling or {}
    if tooling.get("declined"):
        return "declined"
    if tooling.get("deferred"):
        return "deferred"
    return "chosen" if tooling else "open"


def questions(
    profile: dict[str, Any] | None, design: bool = False, mockups: bool = True
) -> list[dict[str, Any]]:
    """The foundation questions, options first-is-default, prefilled from the stack.

    Each carries `batch`: ask batch 1 (at most five) in one message, then batch 2.

    `design` (the stack has a UI layer) widens the last question so DESIGN.md is offered with
    AGENTS.md instead of costing a sixth question. Without `mockups` the screens cannot be
    written now, so only the design rules are offered, with each screen left to its feature.
    """
    out = []
    layers = code_layers(profile)
    if len(layers) > 1:
        single = suggested_shape(profile) == "single"
        options = [
            "one app at the repo root (one language and framework, e.g. Next.js, Django, "
            "Rails, Laravel, one web or mobile app)",
            "separate apps, each in its own folder (e.g. api/ and web/)",
        ]
        out.append(
            {
                "key": "shape",
                "q": "Is this one app, or separate apps in their own folders?",
                "options": options if single else options[::-1],
                "default": 0,
            }
        )
        if single:
            layers = [primary_layer(profile)]
    for layer in layers:
        lang = language_of(profile, layer)
        cat = CATALOG[lang]
        build = str(((profile or {}).get("layers") or {}).get(layer, {}).get("build") or "")
        builds = cat["build"] if build not in cat["build"] else [build]
        out.append(
            {
                "key": f"{layer}",
                "q": f"{'The app' if len(layers) == 1 else layer} ({lang}) tooling: "
                "build / format / lint / test?",
                "options": [
                    f"{builds[0]} · {cat['format'][0]} · {cat['lint'][0]} · {cat['test'][0]}",
                    *(
                        f"{b} · {f} · {lint} · {cat['test'][0]}"
                        for b, f, lint in zip(
                            cat["build"][1:],
                            cat["format"][1:],
                            cat["lint"][1:],
                            strict=False,
                        )
                    ),
                    "tell me your choice",
                ][:4],
                "default": 0,
            }
        )
    out.append(
        {
            "key": "coverage",
            "q": "Minimum line coverage that fails the build?",
            "options": COMMON["coverage"],
            "default": 0,
        }
    )
    out.append(
        {
            "key": "ci_hooks",
            "q": "CI and local hooks?",
            "options": [
                "github-actions + pre-commit",
                "gitlab-ci + pre-commit",
                "github-actions, no hooks",
                "none",
            ],
            "default": 0,
        }
    )
    shown = default_tooling(profile)
    out.append(
        {
            "key": "e2e",
            "q": "End-to-end tests that walk the business flows of each feature (its acceptance "
            "criteria) against the running app? Optional: slower than unit tests, so they run "
            "as `make e2e` and in CI, not in `make check`.",
            "options": runapp.e2e_options(profile, shown),
            "default": 0,
        }
    )
    out.append(
        {
            "key": "ai_workflow",
            "q": (
                "Files for coding agents in the repo? DESIGN.md holds the visual rules from your "
                "mockups, with one file per component and per screen under docs/design/."
                if design and mockups
                else "Files for coding agents in the repo? DESIGN.md holds the visual rules "
                "(colours, type, shapes, states); no mockup is captured, so each feature adds "
                "its own screens under docs/design/."
                if design
                else "AI workflow file for coding agents in the repo?"
            ),
            "options": (
                (AGENT_FILES_WITH_DESIGN if mockups else AGENT_FILES_DESIGN_RULES_ONLY)
                if design
                else COMMON["ai_workflow"]
            ),
            "default": 0,
        }
    )
    # The kit asks at most five questions in one message: number the batches, ask the first,
    # then the next. Nothing is dropped.
    for index, item in enumerate(out):
        item["batch"] = index // 5 + 1
    return out


def default_tooling(profile: dict[str, Any] | None, shape: str | None = None) -> dict[str, Any]:
    shape = shape or suggested_shape(profile)
    if shape not in SHAPES:
        raise ValueError("shape must be single or split")
    tooling: dict[str, Any] = {"shape": shape, "layers": {}}
    layers = code_layers(profile)
    if shape == "single" and len(layers) > 1:
        layers = [primary_layer(profile)]
    for layer in layers:
        lang = language_of(profile, layer)
        cat = CATALOG[lang]
        build = str(((profile or {}).get("layers") or {}).get(layer, {}).get("build") or "")
        build = build if build in cat["cmd"] else cat["build"][0]
        tooling["layers"][layer] = {
            "language": lang,
            "build": build,
            "format": cat["format"][0],
            "lint": cat["lint"][0],
            "test": cat["test"][0],
        }
    tooling.update(
        {
            "coverage": 80,
            "ci": "github-actions",
            "hooks": "pre-commit",
            "ai_workflow": "AGENTS.md",
        }
    )
    best = runapp.e2e_default(profile, tooling)
    tooling["e2e"] = {
        "tool": best["tool"],
        "command": best["command"],
        **({"layer": best["layer"]} if best.get("layer") else {}),
    }
    dev = runapp.dev_default(profile, tooling)
    tooling["run"] = {
        "dev": dev["command"],
        "url": dev["url"],
        **(
            {"layers": {k: v["command"] for k, v in dev["per_layer"].items()}}
            if len(dev["per_layer"]) > 1
            else {}
        ),
    }
    return tooling


def e2e_of(tooling: dict[str, Any] | None) -> dict[str, Any] | None:
    """The chosen end-to-end tests, or None when the owner said no (or never answered)."""
    value = (tooling or {}).get("e2e")
    if not value or value == "none" or (isinstance(value, dict) and value.get("tool") == "none"):
        return None
    return value if isinstance(value, dict) else {"tool": str(value), "command": None}


def commands(tooling: dict[str, Any]) -> dict[str, dict[str, str]]:
    out = {}
    for layer, t in (tooling.get("layers") or {}).items():
        cmd = CATALOG[t["language"]]["cmd"].get(t["build"]) or {}
        out[layer] = {
            key: value.replace("{coverage}", str(tooling.get("coverage", 80)))
            for key, value in cmd.items()
        }
    return out


def makefile(tooling: dict[str, Any], name: str) -> str:
    cmds = commands(tooling)
    targets = ["setup", "fmt", "fmt-check", "lint", "typecheck", "test", "build"]
    lines = [
        f"# {name} — one entry point for humans, CI and coding agents.",
        "# `make check` is the gate: it must pass before every commit and in CI.",
        ".PHONY: "
        + " ".join(
            targets + ["check", "dev", *(["e2e"] if e2e_of(tooling) else []), "coverage", "help"]
        ),
        "",
        "help:  ## list targets",
        "\t@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | sed 's/:.*## /\\t/'",
        "",
    ]
    subs = len(cmds) > 1
    for target in targets:
        steps = []
        for layer, c in cmds.items():
            folder = layer_folder(tooling, layer) if subs else "."
            if target not in c:
                continue
            if subs and folder != ".":
                # Each sub-project has its own Makefile; the root only runs them all.
                steps.append(f"\t$(MAKE) -C {folder} {target}")
            else:
                steps.append(f"\t{c[target]}")
        scope_words = "" if len(cmds) <= 1 else " in every project folder"
        lines.append(f"{target}:  ## {target}{scope_words}")
        lines += steps or ["\t@echo 'nothing to do'"]
        lines.append("")
    lines += [
        "check: fmt-check lint typecheck test  ## the gate: format, lint, types, tests + coverage",
        "",
    ]
    lines += _dev_targets(tooling, list(cmds))
    e2e = e2e_of(tooling)
    if e2e:
        lines.append(f"e2e:  ## end-to-end tests of the business flows ({e2e['tool']})")
        folder = layer_folder(tooling, e2e["layer"]) if e2e.get("layer") and subs else "."
        if folder != ".":
            lines.append(f"\t$(MAKE) -C {folder} e2e")
        else:
            lines.append(
                f"\t{e2e['command']}"
                if e2e.get("command")
                else "\t@echo 'write the e2e command for the chosen tool'; exit 1"
            )
        lines.append("")
    lines += ["coverage: test  ## open the coverage report paths"]
    for layer, c in cmds.items():
        folder = layer_folder(tooling, layer) if subs else "."
        if c.get("coverage-report"):
            where = f"{folder}/" if folder != "." else ""
            lines.append(f"\t@echo '{layer}: {where}{c['coverage-report']}'")
    if any(t.get("language") == "swift" for t in (tooling.get("layers") or {}).values()):
        lines += [
            "",
            ".PHONY: coverage-check",
            "coverage-check:  ## implement platform-specific llvm-cov export and threshold check",
            "\t@echo 'Configure Swift coverage export and enforce the chosen line floor first.'",
            "\t@exit 1",
        ]
    return "\n".join(lines) + "\n"


def _dev_targets(tooling: dict[str, Any], layers: list[str]) -> list[str]:
    """`make dev`: start the app in the dev environment; with several apps, all of them."""
    run = tooling.get("run") or {}
    url = run.get("url")
    where = f" and open {url}" if url else ""
    per_layer = run.get("layers") or {}
    missing = "\t@echo 'write the command that starts the app in development'; exit 1"
    if len(layers) > 1:
        out = [
            f"dev:  ## start every app in the dev environment{where}",
            "\t$(MAKE) -j " + " ".join(f"dev-{layer}" for layer in layers),
            "",
        ]
        for layer in layers:
            command = per_layer.get(layer)
            folder = layer_folder(tooling, layer)
            if folder != ".":
                step = f"\t$(MAKE) -C {folder} dev"
            else:
                step = f"\t{command}" if command else missing
            out += [f"dev-{layer}:  ## start {layer} in the dev environment", step, ""]
        return out
    command = run.get("dev")
    return [
        f"dev:  ## start the app in the dev environment{where}",
        f"\t{command}" if command else missing,
        "",
    ]


def guidelines_of(tooling: dict[str, Any] | None) -> str | None:
    """The address of the working guidelines, or None when the owner dropped them."""
    value = str((tooling or {}).get("guidelines") or GUIDELINES_URL)
    return None if value == "none" else value


def convention_targets(
    profile: dict[str, Any] | None, tooling: dict[str, Any] | None
) -> list[dict[str, str]]:
    """One conventions file per language and per framework of the stack, in layer order.

    Each entry: `slug` (the file is docs/conventions/<slug>.md), `name`, `kind` (language or
    framework) and the `language` it is written in. Empty when the owner chose `none`.
    """
    if (tooling or {}).get("conventions", "docs") == "none":
        return []
    out: list[dict[str, str]] = []

    def add(name: str, kind: str, language: str) -> None:
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        if slug and all(t["slug"] != slug for t in out):
            out.append({"slug": slug, "name": name, "kind": kind, "language": language})

    for layer, entry in ((tooling or {}).get("layers") or {}).items():
        lang = str(entry.get("language") or "")
        if lang:
            add(lang, "language", lang)
        values = ((profile or {}).get("layers") or {}).get(layer) or {}
        for framework in re.split(r"\s*[,;+]\s*", str(values.get("framework") or "")):
            if framework and framework.lower() != lang:
                add(framework, "framework", lang)
    return out


def convention_md(target: dict[str, str]) -> str:
    """The skeleton of one conventions file. The coding agent fills it when it implements the
    foundation: the project's own rules first, then a few trusted pages for the locked
    versions. Each rule is one line with a source tag and a Good/Bad example; nothing here
    names the spec tool."""
    name, kind, lang = target["name"], target["kind"], target["language"]
    seed = [f"- {rule}" for rule in clean_code(lang)] if kind == "language" else []
    if kind == "language":
        sections = [
            ("Naming", "Files, types, functions, tests: only what the linter does not check."),
            ("Structure", "Where each kind of code lives."),
            ("Errors", "How failure is raised, wrapped and shown."),
            ("Tests", "What a unit test looks like here and what to fake."),
            (
                "Idioms",
                "Keep a rule above only where a source backs it. Add the idioms this project "
                "needs; a principle such as DRY or YAGNI only as a concrete rule.",
            ),
        ]
    else:
        sections = [
            ("How we use it", "Which parts of the framework are used and which are not."),
            ("Structure", "Where routes, components, services, models and configuration live."),
            ("Idioms", "The framework's own way to do state, data and errors."),
            ("Tests", "How framework code is tested here."),
        ]
    lines = [
        f"# {name} conventions",
        "",
        f"How we write {name} in this repository"
        + (f" ({lang})." if kind == "framework" and lang else ".")
        + " A rule that differs from a cited guide says so.",
        "",
        "Tooling: UNKNOWN — the formatter and linter and their config files. What they enforce "
        "is not repeated here.",
        "",
        "Each rule: one imperative line with a source tag, then a Good and a Bad example of at "
        f"most three lines each. At most {CONVENTION_MAX_RULES} rules.",
        "",
    ]
    for title, hint in sections:
        body = [f"UNKNOWN — {hint}"]
        if title == "Structure" and kind == "language" and lang in CATALOG:
            body = [f"- Keep this layout: {CATALOG[lang]['structure']}."]
        if title == "Idioms" and seed:
            body = [*seed, "", *body]
        lines += [f"## {title}", "", *body, ""]
    lines += [
        "## Sources",
        "",
        "UNKNOWN — number each page and project file the tags cite: `1. <title>, <address or "
        "path>, read <date>`.",
        "",
    ]
    return "\n".join(lines)


def agents_md(
    tooling: dict[str, Any],
    name: str,
    stack_lines: dict[str, str],
    lock: str | None = None,
    conventions: list[dict[str, str]] | None = None,
    program: dict[str, Any] | None = None,
) -> str:
    """Working guidelines, then this project's gate, layout and coding conventions.

    `program` (kitlib/program.py `place`) is set when the project is one of several: the file
    then lives in the project's own folder and points to the parent map for the others.

    The four opening sections are a fallback in our own words. When the file is created or
    merged in the product repository, the coding agent replaces them with the current text of
    the guidelines address and keeps the `Source:` line. The file stands alone: it never
    names the specification tool or its folder. This function does not emit CLAUDE.md.
    """
    cov = tooling.get("coverage", 80)
    source = guidelines_of(tooling)
    structure = [
        f"- {'app' if len(tooling.get('layers') or {}) == 1 else layer + '/'}: "
        f"{CATALOG[t['language']]['structure']}"
        for layer, t in (tooling.get("layers") or {}).items()
    ]
    rules = [f"- {rule}" for rule in SHARED_CLEAN_CODE]
    before = []
    if conventions:
        before = [
            "Before the first line of code, read the conventions of what you are about to "
            "write. They are rules, not background:",
            "",
            *(f"- {t['name']}: `{CONVENTIONS_DIR}/{t['slug']}.md`" for t in conventions),
            "",
        ]
        rules.append(
            f"- The rules per language and framework are in `{CONVENTIONS_DIR}/` (list above, "
            "under Before writing code). A rule that is missing or wrong is fixed in that "
            "file in the same change, with its source."
        )
    elif len(tooling.get("layers") or {}) == 1:
        rules += [
            f"- {lang} — {rule}" for lang in languages_of(tooling) for rule in clean_code(lang)
        ]
    elif tooling.get("layers"):
        rules.append("- Per-language rules live in each app folder's own AGENTS.md.")
    return "\n".join(
        [
            f"# {name} — instructions for coding agents",
            "",
            "## 1. Think before coding",
            "",
            "State assumptions before writing. When a request has several readings, list them "
            "and ask. When a smaller approach meets the acceptance criteria, name it. "
            "When something is unclear, stop and name what is unclear.",
            "",
            "## 2. Simplicity first",
            "",
            "Write only what the acceptance criteria need. No speculative features, options "
            "or abstractions. No handler for a case that cannot happen.",
            "",
            "## 3. Surgical changes",
            "",
            "Touch only the lines the task needs. Match the existing style. Mention an unrelated "
            "problem instead of fixing it. Remove only what your change made unused.",
            "",
            "## 4. Goal-driven execution",
            "",
            "Turn each task into a test that fails first, make that test pass, then run "
            "`make check`. For several steps, write the plan with a check per step.",
            "",
            *([f"Source: {source}", ""] if source else []),
            *(_part_of(program) if program else []),
            "## Before writing code",
            "",
            *before,
            "Read the task and the code it touches, then stop at the first option that fully "
            "works:",
            "",
            *(f"{n}. {step}" for n, step in enumerate(BEFORE_CODE, 1)),
            "",
            "Then make the change complete:",
            "",
            *(f"- {rule}" for rule in CHANGE_RULES),
            "",
            "Never cut validation at trust boundaries, error and data-loss handling, security "
            "or accessibility.",
            "",
            "## Code describes itself",
            *(f"- {rule}" for rule in CODE_SPEAKS),
            "",
            "End your reply with one or two lines: what you skipped or did not check, and any "
            "risk the user must know.",
            "",
            "## Replies",
            *(f"- {rule}" for rule in REPLY_RULES),
            "",
            (
                "## Stack (fixed; no framework or library outside it without asking)"
                if lock
                else "## Stack (proposed, not fixed yet; ask before adding anything outside it)"
            ),
            *(f"- {k}: {v}" for k, v in stack_lines.items()),
            "",
            "## Commands",
            "- `make setup` — install dependencies from the lockfile",
            "- `make fmt` / `make fmt-check` — format / verify formatting",
            "- `make lint` — static checks, zero warnings",
            "- `make typecheck` — types (where the language has them)",
            f"- `make test` — tests with coverage; below {cov}% line coverage fails",
            "- `make check` — the gate: run it before every commit; CI runs the same",
            "- `make dev` — start the app in the dev environment"
            + (
                f" ({(tooling.get('run') or {})['url']})"
                if (tooling.get("run") or {}).get("url")
                else ""
            ),
            *(
                [
                    f"- `make e2e` — end-to-end tests of the business flows "
                    f"({e2e_of(tooling)['tool']}); needs the running app; CI runs it too"
                ]
                if e2e_of(tooling)
                else []
            ),
            "",
            "## Commits",
            *(f"- {rule}" for rule in COMMIT_RULES),
            "",
            "## Structure",
            *(structure or ["- see the README"]),
            "",
            "## Coding conventions",
            *rules,
            "",
            *(
                [
                    "## Design",
                    "- UI work reads `DESIGN.md` first: tokens, rules, and a map of "
                    "`docs/design/components/` and `docs/design/screens/`.",
                    "- Use the tokens; never invent a color, size or radius. A screen or "
                    "component that is not documented is added to docs/design/ in the same task.",
                    "",
                ]
                if tooling.get("design", "none") != "none"
                else []
            ),
            "## Definition of done",
            "- Every acceptance criterion the task covers has a test.",
            *(
                [
                    "- Every acceptance criterion that is a user or API flow has an end-to-end "
                    "test, and `make e2e` passes."
                ]
                if e2e_of(tooling)
                else []
            ),
            f"- `make check` passes; coverage ≥ {cov}%.",
            "- No new dependency outside the fixed stack.",
            "- The report names the files changed, the tests added and the criteria met.",
            "",
        ]
    )


def convention_rule_findings(text: str) -> list[str]:
    """Size and rule format of one conventions file. A rule is a top-level `- ` line outside
    Sources; it needs a source tag (`[1]`) or an indented Good/Bad example under it."""
    findings: list[str] = []
    lines = text.splitlines()
    if len(lines) > CONVENTION_MAX_LINES:
        findings.append(
            f"{len(lines)} lines, over {CONVENTION_MAX_LINES}; keep the rules that matter"
        )
    rules, bare, section = 0, 0, ""
    for i, line in enumerate(lines):
        if line.startswith("## "):
            section = line[3:].strip()
        if section == "Sources" or not line.startswith("- "):
            continue
        rules += 1
        below = []
        for nxt in lines[i + 1 :]:
            if not nxt.startswith((" ", "\t")):
                break
            below.append(nxt)
        example = any(re.match(r"\s+[-*]\s*(Good|Bad)\b", b) for b in below)
        if not example and not re.search(r"\[\d+\]", line):
            bare += 1
    if rules > CONVENTION_MAX_RULES:
        findings.append(f"{rules} rules, over {CONVENTION_MAX_RULES}; keep the rules that matter")
    if bare:
        findings.append(f"{bare} rule(s) with neither a source tag nor a Good/Bad example")
    return findings


def repo_findings(
    folder: Path, tooling: dict[str, Any], conventions: list[dict[str, str]]
) -> list[str]:
    """What is still wrong with the agent files of a folder (the reference set or the repo).

    AGENTS.md exists and names its guidelines source; every conventions file exists, lists at
    least one source address, has no value left UNKNOWN, stays within the rule and line caps
    and tags or illustrates every rule; and no file names the spec tool.
    """
    findings: list[str] = []
    checked: list[Path] = []
    agents = folder / "AGENTS.md"
    if tooling.get("ai_workflow", "none") != "none":
        if not agents.is_file():
            findings.append("AGENTS.md is missing")
        else:
            checked.append(agents)
            source = guidelines_of(tooling)
            text = agents.read_text(encoding="utf-8")
            if source and source not in text:
                findings.append(f"AGENTS.md does not name its guidelines source ({source})")
            if "## Before writing code" not in text:
                findings.append("AGENTS.md has no 'Before writing code' section")
            for target in conventions:
                rel = f"{CONVENTIONS_DIR}/{target['slug']}.md"
                if rel not in text:
                    findings.append(f"AGENTS.md does not tell the agent to read {rel}")
    for target in conventions:
        path = folder / CONVENTIONS_DIR / f"{target['slug']}.md"
        rel = path.relative_to(folder).as_posix()
        if not path.is_file():
            findings.append(f"{rel} is missing")
            continue
        checked.append(path)
        text = path.read_text(encoding="utf-8")
        sources = re.search(r"^## Sources\n(.*?)(?=^## |\Z)", text, re.M | re.S)
        if not sources or not re.search(r"https?://", sources.group(1)):
            findings.append(f"{rel}: Sources lists no address")
        left = len(re.findall(r"\bUNKNOWN\b", text))
        if left:
            findings.append(f"{rel}: {left} section(s) still UNKNOWN")
        findings += [f"{rel}: {f}" for f in convention_rule_findings(text)]
    for extra in ("Makefile", "DESIGN.md", "README.md"):
        if (folder / extra).is_file():
            checked.append(folder / extra)
    checked += sorted(folder.glob("*/AGENTS.md"))
    for path in checked:
        hit = TOOL_WORDS.search(path.read_text(encoding="utf-8", errors="replace"))
        if hit:
            findings.append(
                f"{path.relative_to(folder).as_posix()} names the specification tool "
                f"('{hit.group(0)}'); the file must stand alone"
            )
    return findings


def shared_doc_findings(folder: Path) -> list[str]:
    """The shared big-picture documents of a parent folder: present, filled, standing alone."""
    from kitlib import layout

    findings: list[str] = []
    for rel, _, _ in layout.SHARED_DOCS:
        path = folder / rel
        if not path.is_file():
            findings.append(f"{rel} is missing")
            continue
        text = path.read_text(encoding="utf-8")
        left = len(re.findall(r"\bUNKNOWN\b", text))
        if left:
            findings.append(f"{rel}: {left} section(s) still UNKNOWN")
        hit = TOOL_WORDS.search(text)
        if hit:
            findings.append(f"{rel} names the specification tool ('{hit.group(0)}')")
    return findings


def layout_findings(
    folder: Path,
    tooling: dict[str, Any],
    profile: dict[str, Any] | None,
    shared: bool = True,
) -> list[str]:
    """`repo_findings` for the whole layout: with several apps, the root guide, the shared
    docs (`shared`: they live in this folder) and every app folder's own files.

    One app: exactly `repo_findings` of the folder."""
    subs = sub_projects(tooling)
    if not subs:
        return repo_findings(folder, tooling, convention_targets(profile, tooling))
    from kitlib import layout

    findings: list[str] = []
    agents = tooling.get("ai_workflow", "none") != "none"
    guide = folder / "AGENTS.md"
    if agents and not guide.is_file():
        findings.append("AGENTS.md (the guide to the apps) is missing")
    elif agents:
        text = guide.read_text(encoding="utf-8")
        for layer in subs:
            at = layer_folder(tooling, layer)
            if at != "." and f"`{at}/AGENTS.md`" not in text:
                findings.append(f"AGENTS.md does not point to `{at}/AGENTS.md`")
        hit = TOOL_WORDS.search(text)
        if hit:
            findings.append(
                f"AGENTS.md names the specification tool ('{hit.group(0)}'); the file must "
                "stand alone"
            )
    if shared:
        findings += shared_doc_findings(folder)
    for layer in subs:
        at = layer_folder(tooling, layer)
        sub = sub_tooling(tooling, layer)
        targets = convention_targets(profile, sub)
        if at == ".":
            own = repo_findings(folder, sub, targets)
            # The root file is also the guide: its own checks above cover the rest.
            findings += [f for f in own if not f.startswith("AGENTS.md is missing")]
            continue
        here = folder / at
        if not here.is_dir():
            findings.append(f"{at}/ is missing")
            continue
        findings += [f"{at}/{f}" for f in repo_findings(here, sub, targets)]
        if not (here / layout.ARCHITECTURE_FILE).is_file():
            findings.append(f"{at}/{layout.ARCHITECTURE_FILE} is missing")
        if not (here / "Makefile").is_file():
            findings.append(f"{at}/Makefile is missing")
    return findings


# What counts as an existing setup, per concern: any one of these files or folders present.
EXISTING = {
    "gate": ["Makefile", "justfile", "Taskfile.yml"],
    "format": [
        ".prettierrc",
        ".prettierrc.json",
        "prettier.config.js",
        ".clang-format",
        ".editorconfig",
        "rustfmt.toml",
        ".rustfmt.toml",
        ".php-cs-fixer.php",
        ".swift-format",
    ],
    "lint": [
        ".eslintrc",
        ".eslintrc.json",
        "eslint.config.js",
        "eslint.config.mjs",
        ".golangci.yml",
        ".golangci.yaml",
        ".rubocop.yml",
        "ruff.toml",
        ".ruff.toml",
        "checkstyle.xml",
        "detekt.yml",
        ".swiftlint.yml",
        "phpstan.neon",
        ".clang-tidy",
        "analysis_options.yaml",
        "clippy.toml",
    ],
    "tests": ["tests", "test", "spec", "__tests__", "src/test"],
    "ci": [".github/workflows", ".gitlab-ci.yml"],
    "agents": ["AGENTS.md"],
    "design": ["DESIGN.md"],
    "hooks": [".pre-commit-config.yaml", "lefthook.yml", ".husky", ".githooks"],
    "ignore": [".gitignore"],
    "readme": ["README.md", "README.rst", "README"],
}


def existing_setup(code_root: Path) -> dict[str, list[str]]:
    """Which foundation pieces a code folder already has, so the feature only adds what is missing.

    Reads names only, never file contents. A pyproject or package manifest that configures a tool
    is not inspected; the implementing agent reads it before changing anything.
    """
    found: dict[str, list[str]] = {}
    for concern, names in EXISTING.items():
        found[concern] = [n for n in names if (code_root / n).exists()]
    return found


def setup_report(roots: list[Path], ui: bool = False) -> dict[str, Any]:
    """What each code folder has and lacks. `complete` means no folder lacks any concern, so the
    foundation feature would add nothing and is not offered. `ui` (a UI layer with mockups) adds
    DESIGN.md as a concern; a codebase without a user interface never lacks it."""
    existing = {str(r): existing_setup(r) for r in roots}
    if not ui:
        for found in existing.values():
            found.pop("design", None)
    missing = {
        path: [concern for concern, names in found.items() if not names]
        for path, found in existing.items()
    }
    return {
        "existing": existing,
        "missing": missing,
        "complete": bool(roots) and not any(missing.values()),
    }


def _slash(home: str, folder: str) -> str:
    """`home` + `folder` + `/`, with `.` meaning the home folder itself."""
    if folder == ".":
        return f"{home}" or "./"
    return f"{home}{folder}/"


def _part_of(spot: dict[str, Any]) -> list[str]:
    """The section of a sub-project's AGENTS.md that places it in the parent repository.

    `spot`: `folder`, `parent` (the path back to the parent, `../../`), `program` (its name)
    and `submodule` (the folder is a git submodule, its own repository)."""
    if spot.get("folder") in (None, "", "."):
        return []
    lines = [
        f"## Part of {spot['program']}",
        "",
        f"This folder is one project of {spot['program']}. Everything here applies inside "
        "this folder only. The other projects, where they live, their conventions and design, "
        f"and how they depend on each other are in `{spot['parent']}AGENTS.md`; the big "
        f"picture is in `{spot['parent']}docs/`. Never edit their files from a task of this "
        "project.",
        "",
    ]
    if spot.get("submodule"):
        lines += [
            "This folder is a git submodule: its own repository. Commit changes here; the "
            "parent repository then records the new commit. Cloned on its own, the parent "
            "files are not there, and everything needed to work here is in this file and "
            "this folder's `docs/`.",
            "",
        ]
    return lines


def languages_of(tooling: dict[str, Any]) -> list[str]:
    seen: list[str] = []
    for entry in (tooling.get("layers") or {}).values():
        lang = str(entry.get("language") or "")
        if lang and lang not in seen:
            seen.append(lang)
    return seen


def _adoption_context(existing: dict[str, Any] | None) -> str:
    """One paragraph for the feature: this is an existing codebase and what was found in it."""
    if not existing:
        return ""
    found = []
    states = existing.get("states") or {}
    if existing.get("kept"):
        found.append("checks and commands kept as they are: " + ", ".join(existing["kept"]))
    if existing.get("pins"):
        found.append("tool versions are pinned by " + ", ".join(existing["pins"]))
    if existing.get("agent_files"):
        found.append(f"agent rules ({states.get('agents')}): " + ", ".join(existing["agent_files"]))
    if states.get("design") in ("migrate", "current"):
        found.append(f"a design set ({states['design']})")
    if existing.get("design_sources"):
        found.append("design facts in " + ", ".join(existing["design_sources"]))
    if existing.get("convention_docs"):
        found.append("coding rules in " + ", ".join(existing["convention_docs"]))
    return (
        " This is an existing codebase: nothing that works is replaced. Found: "
        + ("; ".join(found) if found else "code with no setup files")
        + "."
    )


def _adoption_acs(existing: dict[str, Any] | None, ac) -> list[str]:
    """Extra criteria for an existing codebase: keep, migrate, carry over."""
    if not existing:
        return []
    states = existing.get("states") or {}
    out = []
    if existing.get("kept"):
        out.append(
            ac(
                "What already works keeps working",
                "a repository that already has " + ", ".join(existing["kept"]),
                "the foundation is set up",
                "every existing command, check and CI job still runs with the same name and "
                "result; `make check` calls the existing format, lint and test commands "
                "instead of new ones; only what was missing is added",
            )
        )
    if existing.get("pins") or states.get("stack") in ("create", "migrate"):
        out.append(
            ac(
                "The stack is the one the code already uses",
                "the languages, frameworks and versions the build and pin files name"
                + (f" ({', '.join(existing['pins'])})" if existing.get("pins") else ""),
                "a developer reads the Stack section of `AGENTS.md`",
                "it lists exactly those, with no version changed and no library added; a "
                "difference between the code and the recorded stack was settled with the owner "
                "before anything was written",
            )
        )
    if states.get("agents") in ("migrate", "merge") and existing.get("agent_actions"):
        out.append(
            ac(
                "The existing agent rules are brought up to date",
                "the rules already written in " + ", ".join(existing.get("agent_files") or []),
                "`AGENTS.md` is merged while this feature is implemented",
                "each of these is done: " + "; ".join(existing["agent_actions"]) + ". No "
                "existing rule is lost, and a rule that disagrees with a new one is shown to "
                "the owner",
            )
        )
    if states.get("design") == "migrate":
        out.append(
            ac(
                "The existing design documents are migrated, not rewritten",
                "the `DESIGN.md` and `docs/design/` files the repository already has",
                "they are brought to the current format",
                "every token, component and screen they describe is still described; each "
                "component file has role, anatomy, variants, states, behaviour, style and "
                "rules, each screen file lists its components in order with any picture last; "
                "the design check reports nothing; a value the old files do not give is asked "
                "of the owner, never invented",
            )
        )
    elif states.get("design") == "create" and existing.get("design_sources"):
        out.append(
            ac(
                "The design is read from the code, not invented",
                "the design facts the code already holds in "
                + ", ".join(existing["design_sources"]),
                "`DESIGN.md` is written",
                "its tokens are the values those files define, named as they are named "
                "there; a token the code does not define stays open until the owner confirms it",
            )
        )
    if existing.get("convention_docs") and states.get("conventions") in ("create", "migrate"):
        out.append(
            ac(
                "Existing coding rules are carried over first",
                "the rules the team already wrote in " + ", ".join(existing["convention_docs"]),
                "the conventions files are written",
                "each of those rules appears in the file of its language or framework with "
                "its origin as source; trusted guides only fill what is missing; where a "
                "team rule differs from a guide the team's rule stays and says so; only two "
                "team sources that disagree, or a team rule that is unsafe or deprecated, go "
                "to the owner",
            )
        )
    return out


def feature_sections(
    tooling: dict[str, Any],
    bo: str | None,
    feat_num: str,
    conventions: list[dict[str, str]] | None = None,
    existing: dict[str, Any] | None = None,
    program: dict[str, Any] | None = None,
) -> dict[str, str]:
    """Body sections of the foundation feature, AC IDs numbered for the reserved FEAT.

    `program` (kitlib/program.py `place`): the project is one of several, so every file lands
    in its own folder, and the parent folder's map names it.

    `existing` (kitlib/adopt.py `summary`) is what an existing codebase already has. With it
    the feature adopts: it keeps what works, migrates what is there in another shape, and adds
    only what is missing."""
    cov = int(tooling.get("coverage", 80))
    ci = tooling.get("ci", "github-actions")
    layers = tooling.get("layers") or {}
    home = f"{program['folder']}/" if program else ""
    if len(layers) <= 1:
        where = f"at `{home}`" if program else "at the repo root"
        names = (
            "".join(f"one app {where} ({v['language']}, {v['build']})" for v in layers.values())
            or "none"
        )
    else:
        names = (
            ", ".join(
                f"{_slash(home, layer_folder(tooling, k))} ({v['language']}, {v['build']})"
                for k, v in layers.items()
            )
            + ", each its own sub-project with its own `AGENTS.md`, `Makefile`, "
            "`docs/architecture.md` and conventions"
        )
    subs = sub_projects(tooling)
    n = iter(range(1, 20))

    def ac(title: str, given: str, when: str, then: str) -> str:
        return (
            f"### AC-{feat_num}-{next(n)} — {title}\n\n- **Given** {given}\n- **When** {when}\n"
            f"- **Then** {then}\n"
        )

    setup = "it exits with code 0 and installs only what the lockfile lists"
    if any(v.get("language") == "rust" for v in layers.values()):
        setup = (
            "it exits with code 0, takes project dependencies only from the lockfile and "
            "installs the coverage tool `cargo-llvm-cov` when it is missing"
        )
    acs = [
        ac(
            "Fresh clone sets up in one command",
            "a fresh clone on a machine with the locked runtime versions",
            "a developer runs `make setup`",
            setup,
        ),
        ac(
            "Formatting is enforced",
            "a source file with one wrongly indented line",
            "`make fmt-check` runs",
            "it exits non-zero and names that file; after `make fmt` it exits 0",
        ),
        ac(
            "Lint fails on a violation",
            "a source file with an unused import",
            "`make lint` runs",
            "it exits non-zero and reports the file and line",
        ),
        ac(
            f"Tests run with a {cov}% coverage floor",
            "the sample module and its test",
            "`make test` runs",
            f"tests pass, a coverage report is written, and line coverage below {cov}% "
            "exits non-zero",
        ),
        ac(
            "One gate for humans, CI and agents",
            "the skeleton project",
            "`make check` runs",
            "it runs fmt-check, lint, typecheck and test in that order and exits 0",
        ),
    ]
    if ci != "none":
        acs.append(
            ac(
                "CI blocks a failing change",
                "a pull request where `make check` fails",
                f"the {ci} pipeline runs",
                "the check is red and the merge is blocked",
            )
        )
    if tooling.get("ai_workflow", "none") != "none":
        acs.append(
            ac(
                "Coding agents get the rules from the repo",
                "a coding agent opens the repository",
                "it reads `AGENTS.md`",
                "it finds the working guidelines, a Before writing code section (read the "
                "conventions first, then the six-step ladder that stops at the first option "
                "that works, the rules that make a change complete, what is never cut, the "
                "closing lines on "
                "what was skipped), code that describes itself with no comment that explains it "
                "(only tool, API, safety and license comments), how to reply "
                "in chat, the fixed stack, the `make` commands, "
                "the commit message rules, the structure, the coding conventions and the "
                "definition of done; the file "
                "stands alone and names no specification tool, folder or item ID",
            )
        )
        source = guidelines_of(tooling)
        if source:
            acs.append(
                ac(
                    "Working guidelines are current when the file is written",
                    f"the guidelines published at {source}",
                    "`AGENTS.md` is written or merged while this feature is implemented",
                    "its opening sections are that text as read at that moment (not a copy of "
                    "the reference file), adapted to this project's commands, and a `Source:` "
                    "line gives the address and the date read; when the address cannot be "
                    "read, the reference file's four sections are used and the report says so",
                )
            )
        acs.append(
            ac(
                "An existing AGENTS.md is merged, not replaced",
                "a repository that already has an `AGENTS.md` with its own rules",
                "the foundation is set up",
                "every existing rule is still there, only missing sections are added and no "
                "rule appears twice; where an existing rule and a new one disagree, neither "
                "is changed and both are shown to the owner to decide",
            )
        )
    if conventions:
        files = ", ".join(f"`{t['slug']}.md`" for t in conventions)
        acs.append(
            ac(
                "Conventions per language and framework",
                "the project's formatter and linter config, its written rules and a few typical "
                "files, and after them at most three trusted pages per language and framework "
                "for the locked versions (official guide, a widely used guide or a known "
                "book), read while this feature is implemented",
                f"a developer opens `{CONVENTIONS_DIR}/`",
                f"it holds {files}; each names its formatter and linter once and holds 10 to "
                f"{CONVENTION_MAX_RULES} rules a reviewer can check and no tool enforces, each "
                "one imperative line with a source tag and a Good and a Bad example, in at most "
                f"{CONVENTION_MAX_LINES} lines; Sources numbers every page and project file used "
                "with the date read; a project rule wins over a guide and says so; no section "
                "is left UNKNOWN, no file names a specification tool, and an existing "
                "conventions file keeps every rule no tool enforces",
            )
        )
    design = tooling.get("design", "none")
    agent_file = tooling.get("ai_workflow", "none") != "none"
    if design != "none":
        acs.append(
            ac(
                "UI work has one design source",
                "a coding agent starts a UI task",
                "it reads `DESIGN.md`",
                "it finds the color, type, spacing, radius and component tokens with their "
                "purpose, and a Map whose every row opens a file under `docs/design/`: a "
                "component file gives its role, parts, variants, states, behaviour, rules "
                "and its CSS written with the tokens; a screen file lists its components in "
                "the order they appear and says how the screen looks, with any mockup last "
                "as a reference only; no file names a framework or needs another file",
            )
        )
    run = tooling.get("run") or {}
    acs.append(
        ac(
            "The app starts in the dev environment in one command",
            "a fresh clone after `make setup`",
            "a developer runs `make dev`",
            "the app starts in development mode and prints where to open it"
            # A local http address is written without its scheme: features hold https links.
            + (f" ({run['url'].removeprefix('http://')})" if run.get("url") else "")
            + "; it stops cleanly on Ctrl+C",
        )
    )
    e2e = e2e_of(tooling)
    if e2e:
        acs.append(
            ac(
                "End-to-end tests walk the business flows",
                f"the running app and one sample flow written with {e2e['tool']}",
                "`make e2e` runs, locally and in CI" if ci != "none" else "`make e2e` runs",
                "the sample flow passes, a failing step exits non-zero and names the step, and "
                "the tests live in their own folder outside the unit tests; later features add "
                "one e2e test per acceptance criterion flow",
            )
        )
    acs.append(
        ac(
            "Structure follows the convention",
            "the skeleton project",
            "a developer lists the source folders",
            "they match the structure in `AGENTS.md`, with one sample module and one test",
        )
    )
    if subs and agent_file:
        folders = [_slash(home, layer_folder(tooling, k)) for k in subs]
        acs.append(
            ac(
                "The root guide maps every sub-project",
                f"the repository root{f' `{home}`' if home else ''}, which holds "
                + ", ".join(f"`{f}`" for f in folders),
                "a coding agent opens the root `AGENTS.md`",
                "it finds what each sub-project is, its folder, stack, its own `AGENTS.md`, "
                "conventions and design files, the folder structure, the shared commit rules "
                "and how the sub-projects call each other; the language and framework rules "
                "are in each sub-project, not here",
            )
        )
    if subs:
        acs.append(
            ac(
                "Each sub-project works on its own",
                "a coding agent or developer inside one sub-project folder",
                "they read its `AGENTS.md` and run `make check` there",
                "the file holds that sub-project's stack, structure and conventions only, its "
                "conventions are in its own `docs/conventions/`, its design (when it draws a "
                "user interface) in its own `DESIGN.md` and `docs/design/`, its architecture "
                "in `docs/architecture.md`, and its gate passes without the other folders; "
                "the root `make check` runs every sub-project's gate",
            )
        )
    if subs and agent_file:
        acs.append(
            ac(
                "Shared docs hold the big picture",
                "the root `docs/` folder",
                "a newcomer reads it",
                "`overview.md`, `architecture.md`, `integration.md`, `getting-started.md`, "
                "`deployment.md`, `glossary.md` and `decisions/` describe the whole system with "
                "no UNKNOWN left; details stay in each sub-project's own `docs/`",
            )
        )
    if program:
        acs.append(
            ac(
                "The program map names this project",
                f"the parent folder of `{home}`, which holds the other projects of "
                f"{program['program']}",
                "a coding agent opens the parent folder's `AGENTS.md`",
                f"it finds this project with its folder `{home}`, what it is, its stack and "
                f"`{home}AGENTS.md`, and how the projects depend on each other; it holds no "
                "language or framework rule, and an existing map is merged, never replaced",
            )
        )
    return {
        "Goal": (
            "As a developer or coding agent, I want a project skeleton with one verified quality "
            "gate, so that every later feature starts from the same checks."
            + (f" Business objective: {bo}." if bo else "")
        ),
        "Context": (
            f"Structure: {names}. Coverage floor {cov}%. CI: {ci}. Hooks: "
            f"{tooling.get('hooks', 'none')}. End-to-end tests: "
            f"{(e2e_of(tooling) or {}).get('tool') or 'none'}. Dev run: `make dev`. "
            "Reference files, beside this feature: "
            "`foundation/Makefile`"
            + (", `foundation/AGENTS.md`" if agent_file else "")
            + (f", `foundation/{CONVENTIONS_DIR}/`" if conventions else "")
            + (", `foundation/DESIGN.md` and `foundation/docs/design/`" if design != "none" else "")
            + (
                ". Tool versions: the ones the code already pins; nothing is upgraded here."
                if existing
                else ". Tool versions: current stable from official docs, pinned in the lockfiles."
            )
            + _adoption_context(existing)
            + (
                f" Where: every file lands in `{home}`, this project's own folder, never in the "
                "parent folder; `foundation/program/AGENTS.md` alone is the parent folder's "
                "map of all projects, and `foundation/program/docs/` the shared big-picture docs."
                if program
                else ""
            )
            + (
                " Sub-projects: each folder's files are under `foundation/<folder>/`; the root "
                "`AGENTS.md` is the guide to all of them, and the root `docs/` holds the shared "
                "big picture. A folder that is a git submodule is committed inside itself "
                "first, then the parent repository records the new commit."
                if subs
                else ""
            )
        ),
        "Acceptance criteria": "\n".join(acs + _adoption_acs(existing, ac)),
        "Business rules": (
            f"- Line coverage below {cov}% fails `make test`. Example: "
            f"{cov - 0.1:.1f}% fails, {cov:.1f}% passes."
        ),
        "Edge cases and error behavior": (
            "- A missing runtime or wrong major version: `make setup` exits non-zero and names the "
            "required version.\n- No tests found: `make test` exits non-zero."
        ),
        "Non-functional": (
            "- NFR: run time of `make check` on the skeleton ≤ 120 s on a standard CI runner, "
            "measured from the CI job log."
        ),
        "UI/UX": (
            "None — no screens are built here. Design rules only: `DESIGN.md` (tokens and rules, "
            f"{FORMAT_NOTE}) and `docs/design/` drawn from the confirmed mockups"
            + (
                "; every mockup screen gets its file now."
                if design == "foundation"
                else "; screen files are added by each feature's UI tasks."
            )
            if design != "none"
            else "None — no user interface in the foundation."
        ),
        "Out of scope": (
            "- Deployment and environments beyond local development — reason: a later feature "
            "per target.\n"
            + (
                ""
                if e2e_of(tooling)
                else "- End-to-end tests — reason: the owner chose unit and integration tests "
                "only.\n"
            )
            + "- Feature code — reason: each feature has its own feature."
            + (
                "\n- Screen documents — reason: each feature writes its own when its UI "
                "tasks are planned in sw-forge."
                if design == "per-feature"
                else ""
            )
        ),
        "Dependencies and relations": "None — the first feature of the codebase.",
        "Open questions": "None — the foundation feature has no catalogue source.",
    }


def drop_empty_decisions(text: str) -> str:
    """A generated feature has no conversation: drop the template's empty Decisions table."""
    found = re.search(r"^## Decisions\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    if found and "<Optional:" in found.group(1):
        text = text[: found.start()] + text[found.end() :]
    return text


def _new_feature_script(shared_scripts: Path) -> Path:
    """sw-craft's new_feature.py, from the source tree or from an installed skills folder."""
    skill = shared_scripts.parent.parent  # skills/_shared (source) or skills/<skill>/_shared
    for folder in (skill.parent / "sw-craft", skill / "sw-craft", skill.parent.parent / "sw-craft"):
        script = folder / "scripts" / "new_feature.py"
        if script.is_file():
            return script
    raise ValueError("sw-craft is not installed next to this skill; create FEAT-000 with it")


def create_feature(base: Path, scope: str, feat: str, shared_scripts: Path) -> bool:
    """Create the reserved foundation feature when it is missing, in group `foundation`.

    Returns True when a feature was created.
    """
    import importlib.util

    from kitlib import ids, paths

    created = False
    if not paths.feature_doc(base, feat).is_file():
        script = _new_feature_script(shared_scripts)
        spec = importlib.util.spec_from_file_location("sw_new_feature", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.create(
            base,
            scope,
            ids.FOUNDATION_TITLE,
            template=module.default_template(),
            group=paths.FOUNDATION_GROUP,
            reserved=feat,
        )
        created = True
    return created
