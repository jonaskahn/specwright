"""Where code lives in the product repository: the folders, and what each one may hold.

`AGENTS.md` prints the rows under "Where things are". The folders are a language's or a
framework's usual ones; the coding agent corrects a row when the code differs.
"""

from __future__ import annotations

import re
from typing import Any

# Per language: the folder that holds the code, how a folder name is written there, and
# where its tests live.
HOMES: dict[str, tuple[str, str, tuple[str, str]]] = {
    "java": (
        "src/main/java/<group>/<app>/",
        "lower",
        ("`src/test/java/`", "Tests, in the same packages as the code"),
    ),
    "kotlin": (
        "src/main/kotlin/<package>/",
        "lower",
        ("`src/test/kotlin/`", "Tests, in the same packages as the code"),
    ),
    "typescript": ("src/", "kebab", ("`*.test.ts`, beside the code", "Unit tests")),
    "javascript": ("src/", "kebab", ("`*.test.js`, beside the code", "Unit tests")),
    "python": ("src/<package>/", "snake", ("`tests/`", "Tests, in the same folders as the code")),
    "go": ("internal/", "lower", ("`*_test.go`, beside the code", "Tests")),
    "dart": ("lib/", "snake", ("`test/`", "Tests, in the same folders as `lib/`")),
    "rust": ("src/", "snake", ("`tests/`", "Integration tests; unit tests stay in their module")),
    "c": ("src/", "snake", ("`tests/`", "Tests, in the same folders as `src/`")),
    "php": ("src/", "pascal", ("`tests/`", "Tests, in the same folders as `src/`")),
    "ruby": ("lib/<package>/", "snake", ("`spec/`", "Tests, in the same folders as `lib/`")),
    "swift": ("Sources/<Target>/", "pascal", ("`Tests/<Target>Tests/`", "Tests")),
    "csharp": (
        "src/<App>.",
        "pascal",
        ("`tests/<App>.*.Tests/`", "Tests, one project for each source project"),
    ),
}
# Rows a language always has beside the folder that holds its code.
BESIDE: dict[str, tuple[tuple[str, str], ...]] = {
    "go": (("`cmd/<app>/`", "The start of the program: read the settings, build the parts, run"),),
    "c": (("`include/`", "Public headers"),),
}
PARTS: dict[str, tuple[tuple[str, str], ...]] = {
    "features": (
        ("app", "Start-up, routes and layout"),
        ("features/<name>", "The code of one feature"),
        ("shared", "Code that two or more features use"),
    ),
    "layers": (
        ("api", "Endpoints only: read the request, call the domain, return the answer"),
        ("domain", "The business rules; imports nothing from the other folders"),
        ("infra", "Database, files and calls to other services"),
    ),
}
# Folders a framework already decides.
OWN: dict[str, tuple[tuple[str, str], ...]] = {
    "next": (
        ("`src/app/`", "Routes only"),
        ("`src/features/<name>/`", "The code of one feature"),
        ("`src/shared/`", "Code that two or more features use"),
    ),
    "nuxt": (
        ("`app/pages/`", "Routes only"),
        ("`app/components/`", "Components"),
        ("`app/composables/`", "State and logic that components share"),
        ("`server/`", "Server routes and everything that must stay on the server"),
    ),
    "sveltekit": (
        ("`src/routes/`", "Routes only"),
        ("`src/lib/`", "Components and code that routes use"),
        ("`src/lib/server/`", "Code that must stay on the server"),
    ),
    "astro": (
        ("`src/pages/`", "Routes only"),
        ("`src/components/`", "Components"),
        ("`src/layouts/`", "Page frames"),
        ("`src/content/`", "Content files"),
    ),
    "angular": (
        ("`src/app/<feature>/`", "The code of one feature"),
        ("`src/app/shared/`", "Code that two or more features use"),
    ),
    "rails": (
        ("`app/models/`", "Data and business rules"),
        ("`app/controllers/`", "Read the request, call a model, answer"),
        ("`app/views/`", "Templates"),
        ("`app/jobs/`", "Work that runs later"),
        ("`db/migrate/`", "Database changes"),
    ),
    "django": (
        ("`<project>/`", "Settings and the root of the URLs"),
        ("`<app>/`", "One business area: models, views, forms, URLs and templates"),
        ("`<app>/migrations/`", "Database changes"),
    ),
    "laravel": (
        ("`app/Http/`", "Controllers, requests and middleware"),
        ("`app/Models/`", "Data"),
        ("`app/Actions/`", "Business rules, one class for each action"),
        ("`resources/views/`", "Templates"),
        ("`routes/`", "Routes only"),
        ("`database/migrations/`", "Database changes"),
    ),
}
E2E_FOLDER = re.compile(r"(?:[\w.-]+/)*(?:e2e|integration_test|\.maestro)\b")


def folder_name(part: str, style: str) -> str:
    """`use_cases` as this language writes a folder; a `<placeholder>` stays as it is."""

    def one(name: str) -> str:
        if name.startswith("<") or not name:
            return name
        words = name.split("_")
        if style == "pascal":
            return "".join(w.title() for w in words)
        return {"kebab": "-", "snake": "_"}.get(style, "").join(words)

    return "/".join(one(name) for name in part.split("/"))


def default(framework: str = "", screens: bool = False) -> str:
    if framework in OWN:
        return "framework"
    return "features" if screens else "layers"


def rows(
    language: str,
    framework: str = "",
    structure: str = "",
    screens: bool = False,
    e2e: dict[str, Any] | None = None,
) -> list[tuple[str, str]]:
    """The table of folders for one app: path and what it holds. `screens`: the app draws a
    user interface."""
    if language not in HOMES:
        return []
    home, style, tests = HOMES[language]
    structure = structure or default(framework, screens)
    out = list(BESIDE.get(language, ()))
    if structure == "framework" and framework in OWN:
        out += OWN[framework]
    else:
        out += [(f"`{home}{folder_name(part, style)}/`", holds) for part, holds in PARTS[structure]]
    out.append(tests)
    if e2e:
        found = E2E_FOLDER.search(str(e2e.get("command") or ""))
        folder = found.group(0) if found else "e2e"
        out.append((f"`{folder}/`", "End-to-end tests"))
    return out
