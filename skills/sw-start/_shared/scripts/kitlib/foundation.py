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

from kitlib import agentfile, codenotes, convention, runapp, schema, stacknames, structures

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
    },
}
COMMON = {
    "coverage": ["80", "70", "90"],
    "ci": ["github-actions", "gitlab-ci", "none"],
    "hooks": ["pre-commit (fmt-check + lint)", "none"],
    "ai_workflow": ["AGENTS.md", "none"],
}
# Words no file written for the product repository may contain: those files stand alone.
TOOL_WORDS = re.compile(r"specwright|\bsw-(?:start|craft|forge|ship|view)\b", re.I)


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


def named_layers(profile: dict[str, Any] | None) -> list[str]:
    """The parts of the stack that name a language, one this kit has no tools for included."""
    layers = (profile or {}).get("layers") or {}
    return [k for k in ("backend", "frontend", "mobile") if (layers.get(k) or {}).get("language")]


# Frameworks that are a whole app on their own (UI and server in one codebase).
FULL_STACK = {
    "next",
    "nuxt",
    "svelte",
    "sveltekit",
    "react-router",
    "remix",
    "astro",
    "rails",
    "django",
    "laravel",
    "phoenix",
    "expo",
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
    home = layer_folder(tooling, layer)
    if out.get("existing") and home != ".":
        out["existing"] = [
            line[len(home) + 1 :] for line in out["existing"] if line.startswith(f"{home}/")
        ]
    run = tooling.get("run") or {}
    per_layer = run.get("layers") or {}
    command = per_layer.get(layer) or (run.get("dev") if not per_layer else None)
    # Each app has its own address; the one beside `dev` is the user interface's.
    url = run["urls"].get(layer) if "urls" in run else run.get("url")
    out["run"] = {"dev": command, **({"url": url} if url else {})}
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
    profile: dict[str, Any] | None,
    design: bool = False,
    mockups: bool = True,
    tree: dict[str, Any] | None = None,
    tooling: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """The foundation questions, options first-is-default, prefilled from the stack.

    Each carries `batch`: ask batch 1 (at most five) in one message, then batch 2.

    `design` (the stack has a UI layer) widens the last question so DESIGN.md is offered with
    AGENTS.md instead of costing a sixth question. Without `mockups` the screens cannot be
    written now, so only the design rules are offered, with each screen left to its feature.

    `tree` (kitlib/filetree.py `look`) says whether the file structure is clear; the questions
    about it come first, because they decide where every other file lands. `tooling` holds the
    answers saved so far; the question which frameworks get their own rules needs them.
    """
    from kitlib import filetree

    # Without a look at the repository, only the stack can say what the structure is.
    tree = tree or filetree.look(None, profile, None)
    out = filetree.questions(profile, tree, design)
    shown = tooling if (tooling or {}).get("layers") else default_tooling(profile, tree["shape"])
    out += convention.questions(profile, shown)
    layers = code_layers(profile)
    if tree["shape"] == "single" and len(layers) > 1:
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
            {
                "layers": {k: v["command"] for k, v in dev["per_layer"].items()},
                "urls": {k: v["url"] for k, v in dev["per_layer"].items() if v["url"]},
            }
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


def structure_of(profile: dict[str, Any] | None, tooling: dict[str, Any]) -> dict[str, Any]:
    """The code structure of one app: the owner's choice, or the one its facts suggest.

    `pick`, `why` and `other` are the suggestion, whatever was chosen."""
    layer, entry = next(iter((tooling.get("layers") or {}).items()), ("", {}))
    if not layer:
        layer = next(iter(named_layers(profile)), "")
    values = ((profile or {}).get("layers") or {}).get(layer) or entry
    named = [n.lower() for n, _ in convention.groups(entry, values)["main"]]
    framework = named[0] if named else ""
    screens = (
        # In a split project the design belongs to another app than the backend.
        (tooling.get("design", "none") != "none" and tooling.get("shape") != "split")
        or layer in schema.UI_TASK_LAYERS
        or framework in FULL_STACK
    )
    from kitlib import research

    framework = research.framework(profile, tooling, layer) or framework
    pick, why, other = structures.suggest(framework, screens, tooling.get("facts"))
    return {
        "layer": layer,
        "language": str(entry.get("language") or values.get("language") or "").lower(),
        "framework": framework,
        "screens": screens,
        "structure": entry.get("structure") or pick,
        "check": str(entry.get("import_check") or "").replace("none", ""),
        "pick": pick,
        "why": why,
        "other": other,
    }


def structure_questions(
    profile: dict[str, Any] | None, tooling: dict[str, Any], code: dict[str, list[str]]
) -> list[dict[str, Any]]:
    """Which folders new code gets, shown as a tree. Asked for an app without code (`code`: the
    folders each layer has today) whose framework does not decide it, until it is answered."""
    from kitlib import research

    out = []
    layers = tooling.get("layers") or {}
    unread = {item["layer"] for item in research.needed(profile, tooling)}
    for layer, entry in layers.items():
        if layer in unread:
            continue  # the framework's own documentation comes before a suggestion
        own = sub_tooling(tooling, layer) if len(layers) > 1 else tooling
        shape = structure_of(profile, own)
        lang = shape["language"]
        if entry.get("structure") or code.get(layer) or lang not in structures.HOMES:
            continue
        framework = shape["framework"]
        if shape["pick"] == "framework" and structures.decides(framework):
            continue
        order = [shape["pick"], shape["other"]]
        flag = f" --layer {layer}" if len(layers) > 1 else ""
        rest = [k for k in structures.CHOICES if k not in (*order, "framework")]
        item = {
            "key": f"structure_{layer}",
            "q": f"Which folders does {'the code' if len(layers) == 1 else layer} get?",
            "options": [
                structures.folders_of(framework) if k == "framework" else structures.CHOICES[k][0]
                for k in order
            ],
            "trees": [
                structures.tree(structures.rows(lang, framework, k, shape["screens"]))
                for k in order
            ],
            "why": shape["why"],
            **(
                {"needed": [path.strip("`") for path, _ in structures.fixed(framework, lang)]}
                if structures.known(framework)
                else {}
            ),
            **(
                {"marks": {row["path"]: row["mark"] for row in framework.folders}}
                if isinstance(framework, structures.Researched) and framework.folders
                else {}
            ),
            "others": {k: f"fits {structures.CHOICES[k][1]}" for k in rest},
            "default": 0,
            "save": [f"set{flag} --structure {k}" for k in order],
        }
        tool = structures.import_check(lang, framework)
        if tool:
            item["offer"] = {
                "q": f"With folders that may not import each other: let {tool} refuse a wrong "
                "import? It is a new dependency.",
                "save": f"set{flag} --import-check yes",
            }
        out.append(item)
    return out


def agents_md(
    tooling: dict[str, Any],
    name: str,
    profile: dict[str, Any] | None = None,
    conventions: list[dict[str, str]] | None = None,
    program: dict[str, Any] | None = None,
    folders: list[str] | None = None,
) -> str:
    """The complete rules of one project (kitlib/agentfile.py owns the words).

    `profile` is the stack: its versions are the ones code is written for. `program` places a
    project that is one of several: the way to the parent folder and to the projects it works
    with (`agentfile.neighbours`). `folders` are the ones the code has today
    (`structures.found`). This function does not emit CLAUDE.md.
    """
    entry = next(iter((tooling.get("layers") or {}).values()), {})
    lang = str(entry.get("language") or "")
    e2e = e2e_of(tooling)
    from kitlib import oldfiles

    stays = oldfiles.answers(tooling)
    design = tooling.get("design", "none") != "none" or stays.get("DESIGN.md") == "keep"
    files = [(convention.change(t), f"{convention.DIR}/{t['slug']}.md") for t in conventions or []]
    listed = [path for _, path in files]
    files += [("Any code", d) for d in oldfiles.team_docs(tooling) if d not in listed]
    rows = agentfile.reading(files, design)
    extra = [
        f"Change {old} code only where the request needs it. Write new code with {new}."
        for old, new in convention.old_frameworks(profile, tooling)
    ]
    if not conventions:
        extra += [codenotes.limit(lang, f"{entry.get('format', '')} {entry.get('lint', '')}")]
    types = any("typecheck" in cmd for cmd in commands(tooling).values())
    scope = str((program or {}).get("scope_word") or "")
    shape = structure_of(profile, tooling)
    screens, framework = shape["screens"], shape["framework"]
    if folders:
        table = structures.described(folders, lang, framework)
    else:
        table = structures.rows(lang, framework, shape["structure"], screens, e2e)
    if entry.get("structure") or folders:
        rows.append(
            (
                "A shared part, a new folder, or an import between two",
                "also `docs/architecture.md`",
            )
        )
    return agentfile.render(
        name,
        agentfile.opening(one_of_several=bool(program)),
        [
            (
                "Stack",
                agentfile.stack(
                    stacknames.stack_words(profile, tooling), stacknames.versioned(profile, tooling)
                ),
            ),
            (
                "Where things are",
                agentfile.table(("Path", "Holds"), table) if table else [],
            ),
            (
                "Read before you write",
                agentfile.table(("You change", "Read first"), rows) if rows else [],
            ),
            ("How to make a change", agentfile.way_of_work(bool(rows), bool(e2e))),
            *(
                (heading, agentfile.bullets(body))
                for heading, body in (agentfile.neighbours(program) if program else [])
            ),
            ("Limits", agentfile.limits(screens, extra)),
            ("Stop and ask", agentfile.asking(design)),
            (
                "Commands",
                agentfile.table(
                    ("Command", "Does"),
                    agentfile.commands(
                        tooling.get("coverage", 80),
                        types,
                        (tooling.get("run") or {}).get("url"),
                        bool(e2e),
                    ),
                ),
            ),
            ("Commits", agentfile.bullets(agentfile.commit_rules(scope))),
            ("Replies", agentfile.bullets(agentfile.REPLIES)),
        ],
    )


def repo_findings(
    folder: Path, tooling: dict[str, Any], conventions: list[dict[str, str]]
) -> list[str]:
    """What is still wrong with the agent files of a folder (the reference set or the repo).

    AGENTS.md exists and sends to every conventions file; each of those exists, has no value
    left UNKNOWN, stays within the rule and line caps, shows a Good and a Bad example for every
    rule and names no source; and no file names the spec tool.
    """
    findings: list[str] = []
    checked: list[Path] = []
    agents = folder / "AGENTS.md"
    if tooling.get("ai_workflow", "none") != "none":
        if not agents.is_file():
            findings.append("AGENTS.md is missing")
        else:
            checked.append(agents)
            text = agents.read_text(encoding="utf-8")
            if agentfile.WAY_OF_WORK not in text:
                findings.append("AGENTS.md has no 'How to make a change' section")
            left = len(re.findall(r"\bUNKNOWN\b", text))
            if left:
                findings.append(f"AGENTS.md: {left} place(s) still UNKNOWN")
            for target in conventions:
                rel = f"{convention.DIR}/{target['slug']}.md"
                if rel not in text:
                    findings.append(f"AGENTS.md does not tell the agent to read {rel}")
    for target in conventions:
        path = folder / convention.DIR / f"{target['slug']}.md"
        rel = path.relative_to(folder).as_posix()
        if not path.is_file():
            findings.append(f"{rel} is missing")
            continue
        checked.append(path)
        text = path.read_text(encoding="utf-8")
        left = len(re.findall(r"\bUNKNOWN\b", text))
        if left:
            findings.append(f"{rel}: {left} section(s) still UNKNOWN")
        findings += [f"{rel}: {f}" for f in convention.rule_findings(text)]
    for extra in ("Makefile", "DESIGN.md", "README.md"):
        if (folder / extra).is_file():
            checked.append(folder / extra)
    checked += sorted(folder.glob("*/AGENTS.md"))
    for path in checked:
        text = path.read_text(encoding="utf-8", errors="replace")
        if path.name == "AGENTS.md":
            findings += [
                f"{path.relative_to(folder).as_posix()} still holds '{old}' from an earlier version"
                for old in agentfile.kit_phrases(text)
            ]
        hit = TOOL_WORDS.search(text)
        if hit:
            findings.append(
                f"{path.relative_to(folder).as_posix()} names the specification tool "
                f"('{hit.group(0)}'); the file must stand alone"
            )
    return findings


def file_warnings(
    folder: Path, tooling: dict[str, Any], profile: dict[str, Any] | None
) -> list[str]:
    """What each project's `AGENTS.md` says twice, alone or with one of its conventions files,
    and where it links outside the repository. A child is compared with itself only: every
    project's file is complete on its own."""
    out: list[str] = []
    subs = sub_projects(tooling)
    places = [(layer_folder(tooling, k), sub_tooling(tooling, k)) for k in subs]
    for at, own in places or [(".", tooling)]:
        here = folder / at
        agents = here / "AGENTS.md"
        if not agents.is_file():
            continue
        name = "AGENTS.md" if at == "." else f"{at}/AGENTS.md"
        text = agents.read_text(encoding="utf-8")
        out += [f'{name} says twice: "{said}"' for said in agentfile.repeats(text)]
        out += [
            f"{name} links to {link}: keep it only when the team wrote it"
            for link in re.findall(r"https://[^\s)>`]+", text)
        ]
        for target in convention.targets(profile, own):
            rel = f"{convention.DIR}/{target['slug']}.md"
            if (here / rel).is_file():
                page = (here / rel).read_text(encoding="utf-8")
                said = agentfile.repeats(text, page)
                out += [f'{name} and {rel} both say: "{words}"' for words in said]
    return out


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
        found = repo_findings(folder, tooling, convention.targets(profile, tooling))
        chosen = next(iter((tooling.get("layers") or {}).values()), {}).get("structure")
        at = folder / "docs/architecture.md"
        if chosen and not at.is_file():
            found.append("docs/architecture.md is missing")
        elif chosen and "UNKNOWN" in at.read_text(encoding="utf-8"):
            found.append(
                "docs/architecture.md: a section is still UNKNOWN; fill it, or remove a section "
                "this app has no use for"
            )
        return found
    from kitlib import layout

    findings: list[str] = []
    agents = tooling.get("ai_workflow", "none") != "none"
    guide = folder / "AGENTS.md"
    if agents and not guide.is_file():
        findings.append("AGENTS.md (the guide to the apps) is missing")
    elif agents:
        text = guide.read_text(encoding="utf-8")
        left = len(re.findall(r"\bUNKNOWN\b", text))
        if left and "." not in [layer_folder(tooling, k) for k in subs]:
            findings.append(f"AGENTS.md: {left} place(s) still UNKNOWN")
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
        targets = convention.targets(profile, sub)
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


def _grown(tooling: dict[str, Any], built: set[str]) -> bool:
    """True when the folders in `AGENTS.md` must be there: they were read from code that
    exists, or the app is `built` (kitlib/skeleton.py `built_layers`). Until then an app without
    code has the structure it will get."""
    layers = tooling.get("layers") or {}
    if not layers and tooling.get("research"):
        return "*" in built or bool(built & set(tooling["research"]))
    return (
        "*" in built
        or bool(built & set(layers))
        or not any(entry.get("structure") for entry in layers.values())
    )


def _unnamed(here: Path, text: str, own: dict[str, Any], framework: str) -> list[str]:
    """Folders of an app that hold code while its `AGENTS.md` names neither them, nor a folder
    above or below them."""
    from kitlib import repopaths

    language = str(next(iter((own.get("layers") or {}).values()), {}).get("language") or "")
    known = [n.text for n in repopaths.named(text) if n.text.endswith("/")]
    if not known:
        return []  # a file without folders says nothing about them
    return [
        folder
        for folder in structures.found(here, language, framework)
        if folder.endswith("/") and not any(repopaths.overlap(folder, name) for name in known)
    ]


def path_findings(
    folder: Path,
    tooling: dict[str, Any],
    profile: dict[str, Any] | None,
    known: list[str] | None = None,
    built: set[str] | None = None,
) -> dict[str, list[str]]:
    """The paths the agent files of a repository name and the repository does not have
    (kitlib/repopaths.py). `planned`: folders that come with the code of an app that has none.
    `known`: findings that already call a file missing, so it is not said twice. `built`: the
    layers whose code is there now; a folder with code that `AGENTS.md` leaves out counts too."""
    from kitlib import layout, repopaths

    subs = sub_projects(tooling)
    apps = [(layer_folder(tooling, k), sub_tooling(tooling, k)) for k in subs]
    files: list[tuple[str, str, bool, bool]] = []  # file, its app, conventions?, code there?
    if apps and "." not in [at for at, _ in apps]:
        files.append(("AGENTS.md", ".", False, True))
    for at, own in apps or [(".", tooling)]:
        home = "" if at == "." else f"{at}/"
        code = _grown(own, built or set())
        files += [
            (f"{home}{rel}", at, False, code) for rel in ("AGENTS.md", layout.ARCHITECTURE_FILE)
        ]
        files += [
            (f"{home}{convention.DIR}/{t['slug']}.md", at, True, code)
            for t in convention.targets(profile, own)
        ]
    repo = repopaths.Repo(folder)
    out: dict[str, list[str]] = {"findings": [], "planned": []}
    for at, own in apps or [(".", tooling)]:
        page = folder / at / "AGENTS.md"
        if page.is_file() and _grown(own, built or set()):
            home = "" if at == "." else f"{at}/"
            framework = structure_of(profile, own)["framework"]
            out["findings"] += [
                f"{home}AGENTS.md does not name {f}, which holds code"
                for f in _unnamed(folder / at, page.read_text(encoding="utf-8"), own, framework)
            ]
    for rel, at, documents, code in files:
        path = folder / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for found in repopaths.problems(
            repo, folder / at, text, at=path.parent, documents=documents
        ):
            full = found.text if at == "." else f"{at}/{found.text}"
            if f"{full} is missing" in (known or []):
                continue
            if found.later and not code:
                out["planned"].append(f"{rel}: {found.text} (not built yet)")
            else:
                out["findings"].append(f"{rel} names {found.text}, {found.why}")
    return out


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
    choices = existing.get("choices") or {}
    stay = [f for f, choice in choices.items() if choice == "keep"]
    new = [f for f, choice in choices.items() if choice == "rewrite"]
    moved = [f for f, choice in choices.items() if choice == "migrate" and f != "DESIGN.md"]
    if stay:
        out.append(
            ac(
                "Files that stay are not touched",
                "the files the owner keeps: " + ", ".join(stay),
                "the foundation is set up",
                "each of them is byte for byte the same, and no other file repeats its rules",
            )
        )
    if moved:
        out.append(
            ac(
                "Every rule of a migrated file has a place",
                "the old rules listed in `foundation/notes.md`, from " + ", ".join(moved),
                "the new files are written",
                "each rule stands in one file, which the list names, or the owner decided what "
                "happens to it; two rules that disagree, and a rule the code does not follow, "
                "went to the owner; an old file that another tool reads only leads to "
                "`AGENTS.md`",
            )
        )
    if existing.get("users"):
        out.append(
            ac(
                "What uses a changed file still works",
                "the files that change and what uses them here: "
                + "; ".join(f"{f} ({', '.join(by)})" for f, by in existing["users"].items()),
                "the new files are written",
                "each user still finds the file at its path, each link to a heading still leads "
                "to the same subject, and a check or script that reads the file runs with the "
                "same result",
            )
        )
    if existing.get("outside"):
        out.append(
            ac(
                "Who uses a changed file from outside is not surprised",
                "what the owner named: "
                + "; ".join(f"{f} (used by {who})" for f, who in existing["outside"].items()),
                "the new files are written",
                "the file keeps its path and every heading others link to; what changed for "
                "each user stands in the evidence, with how it was checked or whom the owner "
                "told",
            )
        )
    if new:
        out.append(
            ac(
                "A rewritten file comes from the facts and the code",
                "the old text of " + ", ".join(new) + ", which git holds",
                "the new file is written",
                "it follows the facts in the notes and the code as it is today; nothing is copied "
                "from the old text without a check",
            )
        )
    if (
        states.get("agents") in ("migrate", "merge")
        and existing.get("agent_actions")
        and (not choices or [f for f in moved if convention.DIR not in f])
    ):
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
                "The existing design documents give way to the confirmed design set",
                "the `DESIGN.md` and `docs/design/` files the repository already has, adopted "
                "by the project design set",
                "the foundation brings the confirmed set into the repository",
                "every token, component and screen the old files describe is in the set or "
                "was dropped by the owner; the design check reports nothing",
            )
        )
    elif states.get("design") == "create" and existing.get("design_sources"):
        out.append(
            ac(
                "The design tokens in code match the confirmed design set",
                "the design facts the code already holds in "
                + ", ".join(existing["design_sources"]),
                "the foundation turns the confirmed set's tokens into code",
                "each token keeps the value and name those files define, unless the set "
                "changed it with the owner's yes",
            )
        )
    # A document that stays is linked from AGENTS.md; its rules are not copied.
    docs = [d for d in existing.get("convention_docs") or [] if choices.get(d) != "keep"]
    if docs and states.get("conventions") in ("create", "migrate"):
        out.append(
            ac(
                "Existing coding rules are carried over first",
                "the rules the team already wrote in " + ", ".join(docs),
                "the conventions files are written",
                "each of those rules appears in the file of its language or framework with "
                "its origin in the notes; trusted guides only fill what is missing; where a "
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
    n = iter(range(1, 40))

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
    rules_stay = ((existing or {}).get("choices") or {}).get("AGENTS.md") == "keep"
    if tooling.get("ai_workflow", "none") != "none" and not rules_stay:
        acs.append(
            ac(
                "Coding agents get the rules from the repo",
                "a coding agent opens the repository",
                "it reads `AGENTS.md`",
                "it finds, each in one place: the stack with its versions, what each folder "
                "holds, which file to read for which change, how to make a change (understand, "
                "define done, choose, change, verify, report), the limits, when to stop and ask, "
                "the `make` commands, the commit format and how to reply; no rule stands twice, "
                "nothing links outside the repository, and the file names no specification tool, "
                "folder or item ID",
            )
        )
        acs.append(
            ac(
                "The rules fit this app",
                "the facts in `foundation/notes.md`: what the app does and for whom, what a "
                "mistake costs, the data it holds, who keeps it and for how long",
                "`AGENTS.md` and the conventions are written",
                "the opening lines say what the app is, what a mistake costs and which rule wins "
                "in a conflict; every rule that was added, changed or left out for this app has "
                "the fact behind it in the notes; checks on outside data, protection of data and "
                "security are there whatever the facts say; the notes stay out of the repository",
            )
        )
        if not (existing or {}).get("choices"):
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
        versions = [t for t in conventions if t["kind"] != "topic"]
        acs.append(
            ac(
                "Conventions per language and framework",
                "the project's formatter and linter config, its written rules and a few typical "
                "files, and after them the official pages for exactly these versions: "
                + "; ".join(sorted({convention.versioned(t) for t in versions}))
                + ", read on the web while this feature is implemented",
                f"a developer opens `{convention.DIR}/`",
                f"it holds {files}; the file of a language or framework names its version, its "
                f"formatter and its linter once; each file holds at most {convention.MAX_RULES} "
                "rules a reviewer can check and no tool enforces, each one imperative "
                "line with a Good and a Bad example in the "
                f"project's language, in at most {convention.MAX_LINES} lines; no rule needs a "
                "feature the chosen version lacks; a project rule wins over a guide; no file "
                "holds a source, a link or the name of a specification tool, no section is left "
                "UNKNOWN, and the comment rule stands in each language's file (no comment, "
                "except one that a tool reads); each page read is in `foundation/notes.md` with "
                "its version and the date; an existing conventions file keeps every rule no tool "
                "enforces",
            )
        )
    design = tooling.get("design", "none")
    agent_file = tooling.get("ai_workflow", "none") != "none"
    if design != "none":
        acs.append(
            ac(
                "The confirmed design is in the repository and its tokens are code",
                "the confirmed project design set (`DESIGN.md` and its library)",
                "the foundation is built",
                "`DESIGN.md` and its library sit beside each UI app's `AGENTS.md`, copied "
                "unchanged; every color, type, spacing and radius token exists once in code "
                "as a theme value; no screen or component is drawn or changed here",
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
            "they match the table in "
            + ("`docs/architecture.md`" if rules_stay else "`AGENTS.md`")
            + ", with one sample module and one test",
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
                "it finds each sub-project with its folder, what it does and its stack, which "
                "file to read for which change, the order in which a contract changes and the "
                "commands that run them all; it repeats no rule of a sub-project",
            )
        )
    if subs:
        acs.append(
            ac(
                "Each sub-project works on its own",
                "a coding agent or developer inside one sub-project folder",
                "they read its `AGENTS.md` and run `make check` there",
                "the file holds that sub-project's complete rules and how it works with the "
                "projects it calls or that call it; its conventions are in its own "
                "`docs/conventions/`, its design (when it draws a user interface) in its own "
                "`DESIGN.md` and `docs/design/`, its architecture in `docs/architecture.md`, and "
                "its gate passes without the other folders; the root `make check` runs every "
                "sub-project's gate",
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
                f"it finds this project with its folder `{home}`, what it does, its stack and "
                f"`{home}AGENTS.md`, and the order in which a contract between projects changes; "
                "it repeats no rule of a project, and an existing map is merged, never replaced",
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
            + (f", `foundation/{convention.DIR}/`" if conventions else "")
            + (
                ". Design: the confirmed project design set `design/` (`DESIGN.md` and its "
                "library), drawn on the BA line; copied in, never redrawn"
                if design != "none"
                else ""
            )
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
            "None — no screens are built here. The confirmed project design set (`DESIGN.md`, "
            f"{FORMAT_NOTE}, and its library) is copied into the repository and its tokens "
            "become the theme; the UI skeletons build the frame from it."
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
                "\n- Drawing or changing the design — reason: the design set and each "
                "feature's screens are drawn and confirmed on the BA line."
                if design != "none"
                else ""
            )
        ),
        "Dependencies and relations": "None — the first feature of the codebase.",
        "Open questions": "None — the foundation feature has no catalogue source.",
    }


def drop_empty_decisions(text: str) -> str:
    """A generated feature has no conversation: drop the sections that record one (the choices
    to check and the Decisions table) while they still hold the template's own words."""
    for name in (schema.CHECK_SECTION, "Decisions"):
        found = re.search(rf"^## {re.escape(name)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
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
