"""How the app runs in the dev environment, and how its end-to-end tests run.

Two uses:

- The foundation feature (kitlib/foundation.py) gains `make dev` (start the app locally and say
  where to open it) and, when the owner chose them, `make e2e` (end-to-end tests that walk the
  business flows of each feature's acceptance criteria). The commands below are defaults by
  framework and build tool; the owner confirms them with the foundation questions.
- After a feature is built (`forge.py verify`), the person is asked whether to see it now.
  `detect` finds the run command: the one the owner saved, else a `dev`/`run`/`start`/`serve`
  target in a Makefile, else a `dev`/`start` script in package.json, else a framework marker
  (`manage.py`, `bin/rails`, `artisan`, `pubspec.yaml`). Nothing found → the person is asked
  for the command once and it is saved (`foundation.py set --dev "<command>" --dev-url URL`).

Commands are suggestions the coding agent verifies; nothing here installs or starts anything.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

# framework -> (command template, url or None). {js} is the package runner ("npm run" or
# "pnpm"), {jsx} the exec runner ("npx" or "pnpm exec"), {py} the Python runner ("uv run " or
# ""), {jvm} the JVM runner by build tool.
DEV_BY_FRAMEWORK: dict[str, tuple[str, str | None]] = {
    "next": ("{js} dev", "http://localhost:3000"),
    "nuxt": ("{js} dev", "http://localhost:3000"),
    "react-router": ("{js} dev", "http://localhost:5173"),
    "remix": ("{js} dev", "http://localhost:5173"),
    "react": ("{js} dev", "http://localhost:5173"),
    "vue": ("{js} dev", "http://localhost:5173"),
    "vite": ("{js} dev", "http://localhost:5173"),
    "svelte": ("{js} dev", "http://localhost:5173"),
    "sveltekit": ("{js} dev", "http://localhost:5173"),
    "solid": ("{js} dev", "http://localhost:5173"),
    "astro": ("{js} dev", "http://localhost:4321"),
    "angular": ("{js} start", "http://localhost:4200"),
    "express": ("{js} dev", "http://localhost:3000"),
    "nest": ("{js} start:dev", "http://localhost:3000"),
    "hono": ("{js} dev", "http://localhost:3000"),
    "django": ("{py}python manage.py runserver", "http://localhost:8000"),
    "fastapi": ("{py}fastapi dev", "http://localhost:8000"),
    "flask": ("{py}flask run --debug", "http://localhost:5000"),
    "rails": ("bin/rails server", "http://localhost:3000"),
    "laravel": ("php artisan serve", "http://localhost:8000"),
    "phoenix": ("mix phx.server", "http://localhost:4000"),
    "spring": ("{jvm}", "http://localhost:8080"),
    "spring-boot": ("{jvm}", "http://localhost:8080"),
    "ktor": ("{jvm_run}", "http://localhost:8080"),
    "aspnet": ("dotnet watch run", "http://localhost:5000"),
    "asp.net": ("dotnet watch run", "http://localhost:5000"),
    "flutter": ("flutter run", None),
    "react-native": ("npx expo start", None),
    "expo": ("npx expo start", None),
}
# Without a known framework: what the language alone can run.
DEV_BY_LANGUAGE: dict[str, str] = {
    "go": "go run .",
    "rust": "cargo run",
    "dart": "dart run",
    "csharp": "dotnet watch run",
}
WEB_FRAMEWORKS = {
    k
    for k, (_, url) in DEV_BY_FRAMEWORK.items()
    if url and k not in {"express", "nest", "hono", "fastapi", "spring", "spring-boot", "ktor"}
}
MOBILE = {"flutter", "react-native", "expo"}


def _framework(profile: dict[str, Any] | None, layer: str) -> str:
    values = ((profile or {}).get("layers") or {}).get(layer) or {}
    return str(values.get("framework") or "").strip().lower().replace(" ", "-")


def _runners(build: str) -> dict[str, str]:
    return {
        "js": "pnpm" if build == "pnpm" else "npm run",
        "jsx": "pnpm exec" if build == "pnpm" else "npx",
        "py": "uv run " if build == "uv" else "",
        "jvm": "./gradlew bootRun" if build == "gradle" else "./mvnw spring-boot:run",
        "jvm_run": "./gradlew run" if build == "gradle" else "./mvnw exec:java",
    }


def _layers(tooling: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    return dict((tooling or {}).get("layers") or {})


def dev_default(profile: dict[str, Any] | None, tooling: dict[str, Any] | None) -> dict[str, Any]:
    """`{"command": str | None, "url": str | None, "per_layer": {...}}` for `make dev`.

    Each app folder gets its own command; with several, `make dev` starts them together. A
    layer with no known command gets None: the implementing agent writes it, and the feature
    keeps the criterion that `make dev` starts the app.
    """
    per_layer: dict[str, dict[str, Any]] = {}
    for layer, entry in _layers(tooling).items():
        framework = _framework(profile, layer)
        runners = _runners(str(entry.get("build") or ""))
        found = DEV_BY_FRAMEWORK.get(framework)
        if found:
            command = found[0].format(**runners)
            url = found[1]
        else:
            command = DEV_BY_LANGUAGE.get(str(entry.get("language") or ""))
            url = None
        per_layer[layer] = {"command": command, "url": url, "framework": framework or None}
    saved = (tooling or {}).get("run") or {}
    if saved.get("dev"):
        return {"command": saved["dev"], "url": saved.get("url"), "per_layer": per_layer}
    # The address to open is the user interface's, when the app has one.
    ui = [v["url"] for k, v in per_layer.items() if v["url"] and _is_ui(profile, k)]
    urls = ui or [v["url"] for v in per_layer.values() if v["url"]]
    commands = [v["command"] for v in per_layer.values()]
    command = commands[0] if len(commands) == 1 else None
    return {"command": command, "url": urls[0] if urls else None, "per_layer": per_layer}


def ui_kind(profile: dict[str, Any] | None, tooling: dict[str, Any] | None) -> str:
    """`web`, `mobile` or `api` (no user interface) for the app the foundation sets up."""
    kinds = set()
    for layer in _layers(tooling) or ((profile or {}).get("layers") or {}):
        framework = _framework(profile, layer)
        if framework in MOBILE or layer == "mobile":
            kinds.add("mobile")
        elif framework in WEB_FRAMEWORKS or layer == "frontend":
            kinds.add("web")
    return "web" if "web" in kinds else "mobile" if "mobile" in kinds else "api"


E2E_API: dict[str, str] = {
    "python": "{py}pytest tests/e2e",
    "typescript": "{jsx} vitest run e2e",
    "javascript": "{jsx} vitest run e2e",
    "go": "go test ./e2e/...",
    "java": "{jvm_verify}",
    "kotlin": "{jvm_verify}",
    "rust": "cargo test --test e2e",
    "ruby": "bundle exec rspec spec/e2e",
    "php": "vendor/bin/phpunit --testsuite e2e",
    "csharp": "dotnet test --filter Category=E2E",
    "dart": "dart test test/e2e",
}


def e2e_default(profile: dict[str, Any] | None, tooling: dict[str, Any] | None) -> dict[str, Any]:
    """The recommended end-to-end test tool for this app: `{"tool", "command", "what"}`.

    Web UI → Playwright, driving a real browser through each feature's flows. Flutter →
    integration_test; React Native → Maestro. No UI → API tests against the running service,
    in the language's own test runner. The tests live in their own folder, run with
    `make e2e`, and stay out of `make check` (they need the running app).
    """
    kind = ui_kind(profile, tooling)
    layers = _layers(tooling)
    # The tests drive the app from its user interface when it has one: that app's language.
    pick = next((k for k in layers if _is_ui(profile, k)), next(iter(layers), None))
    first = layers.get(pick, {}) if pick else {}
    build = str(first.get("build") or "")
    lang = str(first.get("language") or "")
    runners = {
        **_runners(build),
        "jvm_verify": "./gradlew e2eTest" if build == "gradle" else "./mvnw verify -Pe2e",
    }
    frameworks = {_framework(profile, k) for k in layers}
    result = _e2e(kind, lang, runners, frameworks)
    return {**result, "layer": pick if len(layers) > 1 else None}


def _is_ui(profile: dict[str, Any] | None, layer: str) -> bool:
    framework = _framework(profile, layer)
    return layer in ("frontend", "mobile") or framework in WEB_FRAMEWORKS or framework in MOBILE


def _e2e(kind: str, lang: str, runners: dict[str, str], frameworks: set[str]) -> dict[str, Any]:
    if kind == "mobile":
        if "flutter" in frameworks or lang == "dart":
            return {
                "tool": "flutter integration_test",
                "command": "flutter test integration_test",
                "what": "app flows on a device or emulator",
            }
        return {
            "tool": "maestro",
            "command": "maestro test .maestro",
            "what": "app flows on a device or emulator",
        }
    if kind == "web":
        if lang == "python":
            command = f"{runners['py']}pytest tests/e2e"
        elif lang in ("typescript", "javascript"):
            command = f"{runners['jsx']} playwright test"
        elif lang == "ruby":
            return {
                "tool": "rails system tests (capybara)",
                "command": "bin/rails test:system",
                "what": "browser flows",
            }
        elif lang == "php":
            return {"tool": "laravel dusk", "command": "php artisan dusk", "what": "browser flows"}
        else:
            command = E2E_API.get(lang, "").format(**runners) or "npx playwright test"
        return {"tool": "playwright", "command": command, "what": "browser flows"}
    command = E2E_API.get(lang)
    return {
        "tool": "api tests",
        "command": command.format(**runners) if command else None,
        "what": "API calls against the running service",
    }


def e2e_options(profile: dict[str, Any] | None, tooling: dict[str, Any] | None) -> list[str]:
    best = e2e_default(profile, tooling)
    return [
        f"yes: {best['tool']}, {best['what']}, one test per acceptance criterion flow "
        "(`make e2e`, also in CI)",
        "no: unit and integration tests only",
        "tell me your choice",
    ]


# ------------------------------------------------------------------ detect in a repository

_MAKE_TARGET = re.compile(r"^(dev|run|start|serve|up)\s*:", re.M)


def detect(roots: list[Path], tooling: dict[str, Any] | None = None) -> dict[str, Any]:
    """How to start the app for a look, from what the repository and the saved answers say.

    `{"command", "cwd", "url", "source"}`, or `{"command": None, "source": None, "missing": ...}`
    when nothing says it. Read-only: it never runs anything.
    """
    saved = (tooling or {}).get("run") or {}
    if saved.get("dev") and saved.get("by") == "owner":
        return {
            "command": saved["dev"],
            "cwd": str(roots[0]) if roots else None,
            "url": saved.get("url"),
            "source": "saved (foundation.py set --dev)",
        }
    for root in roots:
        makefile = root / "Makefile"
        if makefile.is_file():
            found = _MAKE_TARGET.search(makefile.read_text(encoding="utf-8", errors="replace"))
            if found:
                return {
                    "command": f"make {found.group(1)}",
                    "cwd": str(root),
                    "url": saved.get("url"),
                    "source": f"Makefile target `{found.group(1)}`",
                }
        package = root / "package.json"
        if package.is_file():
            try:
                scripts = json.loads(package.read_text(encoding="utf-8")).get("scripts") or {}
            except (ValueError, OSError):
                scripts = {}
            runner = "pnpm" if (root / "pnpm-lock.yaml").is_file() else "npm run"
            for name in ("dev", "start", "serve"):
                if name in scripts:
                    return {
                        "command": f"{runner} {name}",
                        "cwd": str(root),
                        "url": saved.get("url"),
                        "source": f"package.json script `{name}`",
                    }
        markers = (
            ("manage.py", "python manage.py runserver", "http://localhost:8000"),
            ("bin/rails", "bin/rails server", "http://localhost:3000"),
            ("artisan", "php artisan serve", "http://localhost:8000"),
            ("pubspec.yaml", "flutter run", None),
            ("Cargo.toml", "cargo run", None),
            ("go.mod", "go run .", None),
        )
        for marker, command, url in markers:
            if (root / marker).exists():
                return {
                    "command": command,
                    "cwd": str(root),
                    "url": saved.get("url") or url,
                    "source": f"{marker} found",
                }
    return {
        "command": None,
        "cwd": str(roots[0]) if roots else None,
        "url": None,
        "source": None,
        "missing": "How do you start the app in development? (saved with foundation.py set --dev)",
    }


def of(root: Path, scope: str) -> dict[str, Any]:
    """`detect` for one project: its code roots and the answers saved in its stack profile."""
    from kitlib import coderoots, stack

    tooling = (stack.load(stack.path_for(root, scope)) or {}).get("tooling") or {}
    return detect(coderoots.all_roots(root, scope), tooling)
