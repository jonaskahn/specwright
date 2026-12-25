"""Where code lives in the product repository: the folders, and what each one may hold.

`AGENTS.md` prints the rows under "Where things are". The folders are a language's or a
framework's usual ones; the coding agent corrects a row when the code differs.
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from kitlib import appnotes, repopaths, stacknames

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
    "flat": (("", "All the code, one file for each job"),),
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
    "clean": (
        ("domain", "The business rules; imports nothing from the other folders"),
        ("use_cases", "One file for each action, which says what it needs from outside"),
        ("adapters", "Database, files and other services, each as a use case asks for it"),
        ("api", "Endpoints only: read the request, call a use case, return the answer"),
    ),
    "modules": (
        ("app", "Start-up: puts the business areas together"),
        ("modules/<name>", "One business area, with one file that others may import"),
        ("shared", "Code that two or more areas use, without a business rule"),
    ),
}
# The same folder in an app that draws a user interface.
SCREEN_PART = ("screens", "Screens only: show the state, call a use case")
# structure -> its name, when it fits, and why it helps, as docs/architecture.md says it.
CHOICES: dict[str, tuple[str, str, str]] = {
    "framework": (
        "the folders of the framework",
        "the framework already says where things go",
        "The framework decides where things go, so anyone who knows it finds them.",
    ),
    "flat": (
        "one flat folder",
        "a tool, a small library or a prototype",
        "The code is small. More folders would hide it.",
    ),
    "features": (
        "one folder for each feature",
        "an app with many screens and little business logic",
        "A change to one feature stays in one folder.",
    ),
    "layers": (
        "three layers",
        "an API with some business rules",
        "The business rules stay free of the web and the database.",
    ),
    "clean": (
        "clean architecture",
        "many business rules, years of life, outside services that can change",
        "The business rules outlive the database, the web and every outside service.",
    ),
    "modules": (
        "one app with separate business areas",
        "several business areas in one deployable app",
        "Each business area changes alone, and can become its own service later.",
    ),
}
# structure -> folder, and the folders it may import.
IMPORTS: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {
    "features": (
        ("app", ("features/<name>", "shared")),
        ("features/<name>", ("shared",)),
        ("shared", ()),
    ),
    "layers": (("api", ("domain",)), ("infra", ("domain",)), ("domain", ())),
    "clean": (
        ("api", ("use_cases",)),
        ("adapters", ("use_cases", "domain")),
        ("use_cases", ("domain",)),
        ("domain", ()),
    ),
    "modules": (
        ("app", ("modules/<name>", "shared")),
        ("modules/<name>", ("shared",)),
        ("shared", ()),
    ),
}
# The tool of a framework goes before the one of its language.
FRAMEWORK_CHECKS = {"spring-boot": "Spring Modulith"}
# Tools that can refuse a wrong import. Each is a new dependency, so the owner decides.
IMPORT_CHECKS = {
    "csharp": "NetArchTest",
    "go": "depguard",
    "java": "ArchUnit",
    "javascript": "eslint-plugin-boundaries",
    "kotlin": "Konsist",
    "php": "Deptrac",
    "python": "import-linter",
    "ruby": "Packwerk",
    "typescript": "eslint-plugin-boundaries",
}
PROTOTYPE = re.compile(r"\b(weeks?|prototype|experiment|spike|demo|throw-?away)\b", re.I)
SMALL = re.compile(r"\b(tool|cli|command.line|library|package|script)\b", re.I)
SERIOUS = re.compile(
    r"\b(money|paid|payments?|personal|private|patients?|health|legal|fraud|someone else)\b"
    r"|another person",
    re.I,
)
LASTING = re.compile(r"\b(years?|long)\b", re.I)
# From this many business areas on, the first folders are the areas, not the technical layers.
MANY_AREAS = 3
# The folders of a framework: the ones its own documentation shows, and beside them, where it says
# nothing, one folder for each feature. `{home}`: the folder that holds the code in this language
# (HOMES).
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
    "flutter": (
        ("`lib/main.dart`", "The start of the program"),
        ("`lib/ui/<feature>/`", "The screens of one feature and the state behind them"),
        ("`lib/ui/core/`", "Widgets and themes that two or more features use"),
        ("`lib/data/`", "Where data comes from: calls to services, files, the database"),
        ("`lib/domain/`", "Data types and rules that more than one part uses"),
        ("`lib/routing/`", "Which address shows which screen"),
    ),
    "react-router": (
        ("`app/root.tsx`", "The page around every route"),
        ("`app/routes.ts`", "Which address shows which route"),
        ("`app/routes/`", "Routes only: load the data, pick the parts of the page"),
        ("`app/features/<name>/`", "The code of one feature"),
        ("`app/shared/`", "Code that two or more features use"),
    ),
    "remix": (
        ("`app/root.tsx`", "The page around every route"),
        ("`app/routes/`", "Routes only: load the data, pick the parts of the page"),
        ("`app/features/<name>/`", "The code of one feature"),
        ("`app/shared/`", "Code that two or more features use"),
    ),
    "expo": (
        ("`src/app/`", "Routes only: every file here is a screen or a layout"),
        ("`src/features/<name>/`", "The code of one feature"),
        ("`src/shared/`", "Code that two or more features use"),
    ),
    "spring-boot": (
        ("`{home}<App>Application`", "The start of the program, above every area"),
        ("`{home}<area>/`", "One business area: its controller, service and repository"),
        ("`src/main/resources/`", "Settings, templates and database changes"),
    ),
    "nestjs": (
        ("`src/main.ts`", "The start of the program"),
        ("`src/<feature>/`", "One feature: its module, controller and service"),
        ("`src/shared/`", "Code that two or more features use"),
    ),
    "symfony": (
        ("`src/Controller/`", "Read the request, call a service, answer"),
        ("`src/Entity/`", "Data and the rules that belong to it"),
        ("`src/Repository/`", "Database queries"),
        ("`src/Form/`", "Forms and the checks on what they send"),
        ("`templates/`", "Templates"),
        ("`config/`", "Settings and routes"),
        ("`migrations/`", "Database changes"),
    ),
}
# Rows of OWN the framework does not need: its docs show them, and an app may choose others. The
# second value is the structure offered beside them. A framework that is not here decides all.
USUAL: dict[str, tuple[tuple[str, ...], str]] = {
    "next": (("`src/features/<name>/`", "`src/shared/`"), "flat"),
    "astro": (("`src/components/`", "`src/layouts/`", "`src/content/`"), "flat"),
    "angular": (("`src/app/<feature>/`", "`src/app/shared/`"), "flat"),
    "laravel": (("`app/Http/`", "`app/Models/`", "`app/Actions/`"), "layers"),
    "expo": (("`src/features/<name>/`", "`src/shared/`"), "flat"),
    "flutter": (
        (
            "`lib/ui/<feature>/`",
            "`lib/ui/core/`",
            "`lib/data/`",
            "`lib/domain/`",
            "`lib/routing/`",
        ),
        "features",
    ),
    "nestjs": (("`src/<feature>/`", "`src/shared/`"), "layers"),
    "react-router": (("`app/routes/`", "`app/features/<name>/`", "`app/shared/`"), "flat"),
    "remix": (("`app/features/<name>/`", "`app/shared/`"), "flat"),
    "spring-boot": (("`{home}<App>Application`", "`{home}<area>/`"), "layers"),
    "symfony": (("`src/Repository/`", "`src/Form/`"), "layers"),
}
# Where the code of such a framework stands when another structure is chosen.
OWN_HOMES = {
    "angular": "src/app/",
    "astro": "src/",
    "laravel": "app/",
    "next": "src/",
    "react-router": "app/",
    "remix": "app/",
}
# The framework's own folder that takes the place of a part of a structure.
STANDS_FOR: dict[str, dict[str, str]] = {
    "astro": {"app": "`src/pages/`"},
    "expo": {"app": "`src/app/`"},
    "nestjs": {"app": "`src/main.ts`"},
    "next": {"app": "`src/app/`"},
    "react-router": {"app": "`app/routes/`"},
    "remix": {"app": "`app/routes/`"},
    "symfony": {"api": "`src/Controller/`"},
}
# Which folder may import which, for a framework with parts of its own.
OWN_IMPORTS: dict[str, tuple[tuple[str, tuple[str, ...]], ...]] = {
    "flutter": (
        ("`lib/routing/`", ("`lib/ui/<feature>/`",)),
        ("`lib/ui/<feature>/`", ("`lib/ui/core/`", "`lib/data/`", "`lib/domain/`")),
        ("`lib/ui/core/`", ("`lib/domain/`",)),
        ("`lib/data/`", ("`lib/domain/`",)),
        ("`lib/domain/`", ()),
    ),
}
# Where a framework keeps its tests, when its language has another habit.
OWN_TESTS: dict[str, tuple[tuple[str, str], ...]] = {
    "angular": (("`*.spec.ts`, beside the code", "Unit tests"),),
    "django": (("`<app>/tests/`", "Tests of one app"),),
    "laravel": (
        ("`tests/Feature/`", "Tests that send a request through the app"),
        ("`tests/Unit/`", "Tests of one class, without the framework"),
    ),
    "nestjs": (("`*.spec.ts`, beside the code", "Unit tests"),),
    "rails": (("`spec/`", "Tests, in the same folders as `app/`"),),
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


class Researched(str):
    """A framework whose folders were looked up (kitlib/research.py), or have to be. It stands
    where a framework's name stands and brings its own rows, so nothing known about another
    version of it is mixed in."""

    name: str
    folders: list[dict[str, Any]]

    def __new__(cls, name: str, version: str, folders: list[dict[str, Any]]) -> Researched:
        out = super().__new__(cls, f"{name}@{version}")
        out.name, out.folders = name, folders
        return out


def name_of(framework: str) -> str:
    """The framework as a person writes it."""
    return stacknames.written(getattr(framework, "name", framework))


def folders_of(framework: str) -> str:
    """The option of the question that takes the framework's rows."""
    if isinstance(framework, Researched):
        return f"the folders I found for {name_of(framework)}"
    return f"the usual folders of {name_of(framework)}"


def known(framework: str) -> bool:
    """The framework has rows of its own."""
    return bool(framework.folders) if isinstance(framework, Researched) else framework in OWN


def own(framework: str, language: str = "") -> list[tuple[str, str]]:
    """The rows of a framework, written for one language."""
    if isinstance(framework, Researched):
        return [(f"`{row['path']}`", row["holds"]) for row in framework.folders]
    home = HOMES.get(language, ("",))[0]
    end = {"java": ".java", "kotlin": ".kt"}.get(language, "")

    def written(path: str) -> str:
        path = path.replace("Application`", f"Application{end}`").replace("{home}", home)
        return re.sub(r"\.ts(x?)`$", r".js\1`", path) if language == "javascript" else path

    return [(written(path), holds) for path, holds in OWN.get(framework, ())]


def test_rows(language: str, framework: str = "") -> list[tuple[str, str]]:
    """Where the unit tests of an app without code go."""
    rows_ = OWN_TESTS.get(framework) or (HOMES[language][2],)
    if language != "javascript":
        return list(rows_)
    return [(path.replace("*.spec.ts`", "*.spec.js`"), holds) for path, holds in rows_]


def import_check(language: str, framework: str = "") -> str:
    """The tool that can refuse a wrong import, or nothing."""
    return FRAMEWORK_CHECKS.get(framework) or IMPORT_CHECKS.get(language, "")


def decides(framework: str) -> bool:
    """True when the framework needs every folder of its table, so there is nothing to choose."""
    if isinstance(framework, Researched):
        return known(framework) and all(f["mark"] == "needs" for f in framework.folders)
    return framework in OWN and framework not in USUAL


def fixed(framework: str, language: str = "") -> list[tuple[str, str]]:
    """The rows the framework itself needs, whatever structure is chosen."""
    if isinstance(framework, Researched):
        rows_ = own(framework)
        marks = [row["mark"] for row in framework.folders]
        return [row for row, mark in zip(rows_, marks, strict=True) if mark == "needs"]
    free = USUAL.get(framework, ((), ""))[0]
    raw = OWN.get(framework, ())
    return [
        row
        for (path, _), row in zip(raw, own(framework, language), strict=True)
        if path not in free
    ]


def suggest(
    framework: str = "", screens: bool = False, facts: dict[str, Any] | None = None
) -> tuple[str, str, str]:
    """The structure that fits, why, and the next best one. From facts only: a fact nobody
    gave never makes the structure bigger."""
    cost, life, kind = (str((facts or {}).get(key) or "") for key in ("cost", "life", "kind"))
    many = len(appnotes.areas({"facts": facts})) >= MANY_AREAS
    if known(framework):
        if decides(framework):
            return "framework", CHOICES["framework"][1], ""
        other = USUAL.get(framework, ((), "features" if screens else "layers"))[1]
        if many and other == "layers":
            other = "modules"
        why = "its own documentation shows them"
        if isinstance(framework, Researched):
            why = "the official pages I read support them"
        return "framework", why, other
    if PROTOTYPE.search(life) or PROTOTYPE.search(kind):
        return "flat", "it is a prototype", "features" if screens else "layers"
    if screens:
        return "features", "a change to one screen then stays in one folder", "flat"
    if SMALL.search(kind) or not (framework or kind):
        return "flat", "nothing says it is more than a small program", "layers"
    if many:
        return "modules", "the brief names several business areas", "layers"
    if SERIOUS.search(cost) and LASTING.search(life):
        return "clean", "a mistake is expensive and the app stays for years", "layers"
    return "layers", "the rules stay apart from the web and the database", "flat"


def path_of(language: str, part: str, framework: str = "") -> str:
    """The path of one part of a structure, as this language writes it."""
    home, style, _ = HOMES[language]
    home = OWN_HOMES.get(framework, home)
    name = folder_name(part, style)
    return f"{home}{name}/" if name else f"{home.rstrip('.')}/".replace("//", "/")


def parts(structure: str, screens: bool = False) -> list[tuple[str, str]]:
    """The folders of a structure, where the framework does not decide them."""
    out = list(PARTS[structure])
    if structure == "clean" and screens:
        out[-1] = SCREEN_PART
    return out


def rows(
    language: str,
    framework: str = "",
    structure: str = "",
    screens: bool = False,
    e2e: dict[str, Any] | None = None,
) -> list[tuple[str, str]]:
    """The table of folders for one app: path and what it holds. `screens`: the app draws a
    user interface."""
    looked_up = isinstance(framework, Researched)
    structure = structure or suggest(framework, screens)[0]
    if language not in HOMES and not known(framework):
        return []
    out = [] if looked_up else list(BESIDE.get(language, ()))
    if structure == "framework" and known(framework) or language not in HOMES:
        out += own(framework, language)
    else:
        structure = "features" if structure == "framework" else structure
        needed = fixed(framework, language)
        stand_in = [
            row
            for row in own(framework, language)
            if row not in needed and row[0] in STANDS_FOR.get(framework, {}).values()
        ]
        out += needed + stand_in
        out += [
            (f"`{path_of(language, part, framework)}`", holds)
            for part, holds in parts(structure, screens)
            if not (known(framework) and part in ("app", *STANDS_FOR.get(framework, ())))
        ]
        if looked_up:
            taken = [path.strip("`") for path, _ in out]
            out = [r for r in BESIDE.get(language, ()) if r[0].strip("`") not in taken] + out
    if language in HOMES and not (looked_up and any(_holds_tests(p) for p, _ in out)):
        out += test_rows(language, framework)
    if e2e:
        found = E2E_FOLDER.search(str(e2e.get("command") or ""))
        folder = found.group(0) if found else "e2e"
        out.append((f"`{folder}/`", "End-to-end tests"))
    return out


# How the files of tests beside the code may end: a team keeps the one it has.
BESIDE_CODE = re.compile(r"\.(spec|test)\.([jt]s)x?$")
# What each language's source files end with.
SOURCES = {
    "c": (".c", ".h", ".cc", ".cpp", ".cxx", ".hpp"),
    "csharp": (".cs",),
    "dart": (".dart",),
    "go": (".go",),
    "java": (".java",),
    "javascript": (".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte"),
    "kotlin": (".kt",),
    "php": (".php",),
    "python": (".py",),
    "ruby": (".rb",),
    "rust": (".rs",),
    "swift": (".swift",),
    "typescript": (".ts", ".tsx", ".vue", ".svelte", ".astro"),
}
# Files that are no code, for a language that is not in the list.
NO_CODE = re.compile(
    r"^[^.]*$|\.(css|csv|gif|ico|jpe?g|json|lock|md|png|rst|svg|toml|txt|ya?ml|xml)$", re.I
)
SKIP = {"node_modules", "dist", "build", "target", "vendor", "venv", "coverage", "generated"}
TESTS = {"test", "tests", "spec", "e2e", "integration_test", "__tests__", "Tests"}
# A folder that only holds the real ones, so its own folders are listed.
HOLDERS = {"src", "lib", "app", "internal", "Sources", "pkg"}
MAX_ROWS = 14
UNSET = "UNKNOWN — what it holds"


def found(code: Path | None, language: str, framework: str = "") -> list[str]:
    """The folders that hold source files today, relative to the app, tests last: a folder, or
    `*.spec.ts` for tests beside the code. Empty for an app that has no code yet."""
    if not (code and code.is_dir() and language):
        return []

    def is_code(name: str) -> bool:
        ends = SOURCES.get(language)
        return name.endswith(ends) if ends else not NO_CODE.search(name)

    holds: set[Path] = set()
    beside: dict[str, int] = {}
    for at, folders, files in os.walk(code):
        folders[:] = sorted(f for f in folders if f not in SKIP and not f.startswith((".", "_")))
        # A config file at the root (`vite.config.ts`) is no code of the app.
        if Path(at) != code and any(is_code(f) for f in files):
            here = Path(at).relative_to(code)
            holds.update([here, *here.parents])
            if not set(here.parts) & TESTS:
                for end in (BESIDE_CODE.search(f) for f in files):
                    if end:
                        name = f"*.{end[1]}.{end[2]}"
                        beside[name] = beside.get(name, 0) + 1
    top = Path(".")
    fixed = {path.strip("/") for path in _by_folder(framework, language)}

    def ends_here(at: Path) -> bool:
        return at.as_posix() in fixed or _has_code(code / at, is_code)

    def below(at: Path) -> list[Path]:
        inside = (p for p in holds if p != top and p.parent == at)
        return sorted(p for p in inside if p.name not in TESTS)

    out: list[Path] = []
    for at in below(top):
        # Follow the one folder that leads to the code: src/main/java/com/shop/.
        while len(below(at)) == 1 and not ends_here(at):
            at = below(at)[0]
        opened = at.name in HOLDERS or len(below(top)) == 1
        inside = below(at) if opened and at.as_posix() not in fixed else []
        out += inside or [at]
    tests = [p for p in holds if p.parent == top and p.name in TESTS]
    most = [max(beside, key=lambda name: beside[name])] if beside else []
    return [f"{p.as_posix()}/" for p in [*out[:MAX_ROWS], *sorted(tests)]] + most


def _by_folder(framework: str, language: str) -> dict[str, tuple[str, str]]:
    """The rows of a framework by the folder that stands in a repository: `src/features/<name>/`
    is `src/features/`. A folder with free names right under the code is none of them."""
    home = OWN_HOMES.get(framework, HOMES.get(language, ("",))[0])
    return {
        re.sub(r"/<[^<>/]+>/$", "/", path): (f"`{path}`", holds)
        for path, holds in ((p.strip("`"), h) for p, h in own(framework, language))
        if not path.startswith(f"{home}<")
    }


def _has_code(folder_: Path, is_code: Callable[[str], bool]) -> bool:
    return any(p.is_file() and is_code(p.name) for p in folder_.iterdir())


def described(folders: list[str], language: str, framework: str = "") -> list[tuple[str, str]]:
    """The table of folders for code that exists. Only what the framework fixes is filled; the
    agent reads the code for the rest."""
    known = _by_folder(framework, language)

    def row(path: str) -> tuple[str, str]:
        if path.startswith("*."):
            return (f"`{path}`, beside the code", "Unit tests")
        if path.rstrip("/") in TESTS:
            return (f"`{path}`", "Tests")
        return known.get(path, (f"`{path}`", UNSET))

    out = [row(path) for path in folders]
    if language in HOMES and not any(_is_test(path) for path in folders):
        out += test_rows(language, framework)
    return out


def closest(folders: list[str], framework: str = "", language: str = "") -> str:
    """The structure the folders of existing code look most like; `own` when they are like none,
    because a team may have a way of its own."""
    if decides(framework):
        return "framework"
    code = [f for f in folders if not _is_test(f)]
    shown = [path.strip("`") for path, _ in own(framework, language)]
    needed = [path.strip("`") for path, _ in fixed(framework, language)]

    def among(folder: str, paths: list[str]) -> bool:
        return any(repopaths.overlap(folder, path) for path in paths)

    # Only a folder with a name says something; `<feature>/` right under the code fits any.
    home = OWN_HOMES.get(framework, HOMES.get(language, ("src/",))[0])
    named = [p for p in shown if not p.startswith(f"{home}<")]
    seen = [p for p in named if among(p, code)]
    if len(seen) > 2 or 2 * len([f for f in code if among(f, named)]) > len(code):
        return "framework"
    left = [f for f in code if not among(f, needed)]
    names = {re.sub(r"[^a-z]", "", part.lower()) for f in left for part in f.split("/")}
    if names & {"usecases", "adapters", "ports", "application"} and "domain" in names:
        return "clean"
    if "modules" in names:
        return "modules"
    if "features" in names:
        return "features"
    layered = {"api", "routes", "routers", "controllers", "handlers", "services", "domain"}
    stored = {"infra", "infrastructure", "repositories", "models", "db", "database", "store"}
    if names & layered and names & (stored | {"domain", "services"}):
        return "layers"
    if left and all(among(f, shown) for f in left):
        return "framework"
    return "flat" if len(code) < 2 else "own"


def _holds_tests(path: str) -> bool:
    """A row of the table that says where tests go: `test/`, `*_test.go`."""
    return _is_test(path.strip("`")) or bool(re.search(r"\*\S*(test|spec)", path))


def _is_test(folder: str) -> bool:
    return folder.startswith("*.") or folder.strip("/").split("/")[0] in TESTS


def _free(framework: str, language: str) -> str:
    """One sentence: what the framework needs, and that the rest is a choice."""
    if decides(framework):
        return f"{name_of(framework)} decides where things go, so anyone who knows it finds them."
    name = name_of(framework)
    needed = [path for path, _ in fixed(framework, language)]
    if not needed:
        return f"{name} needs no folder here. The folders are this team's choice."
    words = needed[0] if len(needed) == 1 else ", ".join(needed[:-1]) + " and " + needed[-1]
    return f"{name} needs {words}. The other folders are this team's choice."


def _own_imports(framework: str, language: str) -> list[tuple[str, list[str]]]:
    """Which folder of a framework may import which, when it has one folder for each feature
    and one they share. Nothing for a framework with other folders."""
    if isinstance(framework, Researched):
        return [
            (f"`{row['path']}`", [f"`{to}`" for to in row["may_import"]])
            for row in framework.folders
            if "may_import" in row
        ]
    if framework in OWN_IMPORTS:
        return [(path, list(may)) for path, may in OWN_IMPORTS[framework]]
    if framework not in USUAL:
        return []
    paths = [path for path, _ in own(framework, language)]
    area = next((p for p in paths if p.strip("`/").endswith(">")), None)
    common = next((p for p in paths if p.strip("`/").endswith("shared")), None)
    if not (area and common):
        return []
    first = STANDS_FOR.get(framework, {}).get("app")
    start = [first] if first else [path for path, _ in fixed(framework, language)]
    return [*((p, [area, common]) for p in start), (area, [common]), (common, [])]


def architecture(
    language: str,
    framework: str,
    structure: str,
    screens: bool,
    existing: list[str] | None = None,
    check: str = "",
) -> list[str]:
    """`## Structure` of docs/architecture.md: the choice, its reason, and which folder may
    import which. What each folder holds stands in AGENTS.md."""
    label, _, reason = CHOICES.get(structure, ("", "", ""))
    lines = ["## Structure", ""]
    if existing:
        like = (
            f"The folders are closest to {label}." if label else "The folders are the team's own."
        )
        if structure == "framework":
            like = f"The folders follow the ones {name_of(framework)} shows."
        return [
            *lines,
            like,
            "",
            "UNKNOWN — which folder imports which today, read from the code, and what new code "
            "follows.",
            "",
        ]
    if language not in HOMES and not known(framework):
        return [*lines, "UNKNOWN — the folders of the code, and what each one may import.", ""]
    looked_up = isinstance(framework, Researched)
    structure = structure if language in HOMES else "framework"
    if structure == "framework" and (framework in USUAL or looked_up):
        lines += [_free(framework, language), ""]
    else:
        lines += [f"{label[0].upper()}{label[1:]}. {reason}", ""]
    if structure == "flat":
        return [*lines, "When a part gets a folder of its own, write here what it may import.", ""]
    if structure == "framework":
        table = _own_imports(framework, language)
        if framework == "spring-boot":
            lines += ["One area reads another only through the class it offers to others."]
            return [*lines, *_refuses(check), ""]
        if not table and looked_up:
            return [*lines, "UNKNOWN — which folder may import which.", ""]
        if not table:
            return [
                *lines,
                "The framework calls these folders. A business rule imports nothing from a route, "
                "a controller or a template.",
                "",
            ]
    else:
        swap = {"api": SCREEN_PART[0]} if structure == "clean" and screens else {}
        instead = STANDS_FOR.get(framework, {})

        def shown(part: str) -> str:
            if part in instead:
                return instead[part]
            return f"`{path_of(language, swap.get(part, part), framework)}`"

        table = [
            (shown(p), [shown(to) for to in may])
            for p, may in IMPORTS[structure]
            if p in instead or not (known(framework) and p == "app")
        ]
    lines += ["| Folder | May import |", "| --- | --- |"]
    lines += [f"| {path} | {', '.join(may) or 'none of the others'} |" for path, may in table]
    lines += [""]
    if structure in ("layers", "clean"):
        lines += ["The start of the program is the one place that may import all of them."]
    if structure == "features" or (structure == "framework" and not looked_up):
        lines += ["One feature never imports another."]
    if structure == "modules":
        lines += [
            "One area reads another only through the file it offers to others. An area with many "
            "business rules keeps them in a folder of their own, free of the web and the database."
        ]
    return [*lines, *_refuses(check), ""]


def _refuses(check: str) -> list[str]:
    """The line that names the tool behind the table."""
    if not check:
        return []
    where = "the tests" if check in FRAMEWORK_CHECKS.values() else "`make lint`"
    return [f"{check} refuses any other import in {where}."]


def tree(rows_: list[tuple[str, str]]) -> str:
    """The folders as the owner sees them in a question."""
    plain = [(path.replace("`", ""), holds) for path, holds in rows_]
    wide = max(len(path) for path, _ in plain) + 3
    return "\n".join(f"{path:<{wide}}{holds}" for path, holds in plain)
