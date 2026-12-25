"""The skeleton: the frame every business feature of one app lives in.

FEAT-000 foundation sets up how the team works (tooling, `make check`, CI, AGENTS.md) and
holds no product code. A **skeleton** is the thinnest running version of one app: its layout
and navigation, its shared screen states, its API client and error format, its health
endpoint or command structure, with no business logic. Each business feature then only fills
in its own screens, endpoints or commands.

- One skeleton per app (one per code layer that is an app: `frontend`, `mobile`, `backend`),
  each its own feature in the group `foundation`, beside FEAT-000. They are reserved with the
  foundation at setup, so they take FEAT-001, FEAT-002 … and every business feature comes
  later.
- What it holds depends on the kind of app (`KINDS`): web, mobile, desktop, api, cli, worker,
  library. Core items are proposed; the owner picks. **Thin**: only what the first
  milestone's features need; anything else is added by the feature that needs it.
- UI apps carry a **screen map** beside the feature (`screen-map.md`): every screen the
  features need, its route, where it is reached from, its milestone, and whether it needs a
  signed-in user. The owner accepts it with the feature; `check_screen_map` keeps it whole.
- **Close to the design.** When the project has mockups or a design set (`DESIGN.md` and
  its library, drawn on the BA line, brought in by FEAT-000), a UI skeleton builds from it:
  the shared components of the component files (every variant and state, styled only through the
  tokens), a dev-only catalogue page that shows them, the layout of `DESIGN.md`, and each
  placeholder screen laid out as its screen file says (regions and components in order) with
  sample content. Each screen with a mockup is then compared with it side by side. Mockups
  but no component files yet: the shared components are documented first
  (`foundation.py design-new --component`). The words decide; a mockup is a reference.
- Sign-in is a boundary only: the skeleton marks which screens or endpoints need a signed-in
  user, behind a placeholder. Real sign-in is a business feature.
- Offered and reserved with the foundation (the app kinds are known once the stack is
  locked). sw-craft drafts a skeleton without a user interface first; a UI skeleton is drafted
  after the first product split, when the screens and the first milestone are agreed.

Answers live in `stack.yaml` under `skeleton:` (outside the stack hash, so saving them never
unlocks the stack).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from kitlib import design as design_lib
from kitlib import frontmatter, ids, paths, runapp

# The skeletons are part of the foundation: FEAT-000 and one feature per app, reserved
# together at setup, so they take FEAT-001, FEAT-002 … and every business feature comes later.
GROUP = paths.FOUNDATION_GROUP
SCREEN_MAP = "screen-map.md"
UI_KINDS = ("web", "mobile", "desktop")
APP_LAYERS = ("frontend", "mobile", "backend")

DESKTOP = {
    "electron",
    "tauri",
    "gpui",
    "egui",
    "eframe",
    "iced",
    "slint",
    "wails",
    "qt",
    "pyqt",
    "pyside",
    "wpf",
    "winui",
    "avalonia",
    "javafx",
    "swing",
    "maui",
    "compose",
}
CLI = {"click", "typer", "cobra", "clap", "commander", "oclif", "picocli", "argparse", "thor"}
WORKER = {
    "celery",
    "sidekiq",
    "temporal",
    "airflow",
    "dagster",
    "prefect",
    "bullmq",
    "rq",
    "hangfire",
    "quartz",
}

Item = tuple[str, str, bool, tuple[str, str, str]]  # key, label, core, (given, when, then)

KINDS: dict[str, dict[str, Any]] = {
    "web": {
        "title": "Web app skeleton",
        "items": [
            (
                "layout",
                "shared layout: header, main navigation, content area",
                True,
                (
                    "the app running in the dev environment",
                    "any screen of the screen map opens",
                    "it shows inside the shared layout of 3 parts (app name, main navigation, "
                    "content area) and the navigation marks where the user is",
                ),
            ),
            (
                "navigation",
                "routing between the screens of the screen map",
                True,
                (
                    "the screen map and its routes",
                    "a user follows the 'Reached from' links from the start screen, and opens a "
                    "route directly as a deep link",
                    "every screen opens at its route, back and forward work, and a deep link opens "
                    "the screen directly",
                ),
            ),
            (
                "not-found",
                "404 and error pages",
                True,
                (
                    "the app running",
                    "a user opens a route that is not in the screen map, or a screen fails while "
                    "rendering",
                    "a not-found page or an error page shows, each with 1 way back to the start "
                    "screen; nothing blank",
                ),
            ),
            (
                "states",
                "loading, empty and error states every screen reuses",
                True,
                (
                    "a placeholder screen whose data call takes more than 1 s, returns 0 items, "
                    "or fails",
                    "the screen opens",
                    "it shows the shared loading state, the shared empty message, or the shared "
                    "error state with a retry that calls again",
                ),
            ),
            (
                "api-client",
                "one API client with shared error handling",
                True,
                (
                    "the API base address set in the environment",
                    "a screen calls the API and the call answers with status 500",
                    "the shared error state shows, and the failure is logged with its request ID",
                ),
            ),
            (
                "auth-boundary",
                "sign-in boundary (placeholder, no real sign-in)",
                True,
                (
                    "a screen marked 'signed in' in the screen map and no session",
                    "a user opens it",
                    "the sign-in placeholder shows; screens not marked open without a session",
                ),
            ),
            (
                "theme",
                "theme from DESIGN.md tokens",
                False,
                (
                    "the design tokens in `DESIGN.md`",
                    "any screen renders",
                    "colours, type and spacing come from the tokens only",
                ),
            ),
            (
                "i18n",
                "translations setup",
                False,
                (
                    "2 languages in the message catalogue",
                    "the user switches language",
                    "every visible text changes; a missing key shows the key and is logged",
                ),
            ),
            (
                "notifications",
                "shared notices (success, error)",
                False,
                (
                    "1 action that succeeds and 1 that fails",
                    "each finishes",
                    "a short notice says so and disappears by itself; errors stay until closed",
                ),
            ),
        ],
    },
    "mobile": {
        "title": "Mobile app skeleton",
        "items": [
            (
                "navigation",
                "tabs or stack navigation between the screens of the screen map",
                True,
                (
                    "the screen map",
                    "a user follows the 'Reached from' links from the start screen",
                    "every screen opens, the system back gesture goes back, and tabs keep their "
                    "place",
                ),
            ),
            (
                "deep-links",
                "deep links to screens",
                False,
                (
                    "a deep link to 1 screen of the screen map",
                    "it is opened on a device with the app installed",
                    "the app opens on that screen",
                ),
            ),
            (
                "states",
                "loading, empty and error states every screen reuses",
                True,
                (
                    "a placeholder screen whose data call takes more than 1 s, returns 0 items, "
                    "or fails",
                    "the screen opens",
                    "it shows the shared loading state, empty message, or error with a retry",
                ),
            ),
            (
                "api-client",
                "one API client with shared error and offline handling",
                True,
                (
                    "the API base address per build flavour",
                    "a call answers with status 500, or the device is offline",
                    "the shared error or offline state shows, and the failure is logged",
                ),
            ),
            (
                "auth-boundary",
                "sign-in boundary (placeholder, no real sign-in)",
                True,
                (
                    "a screen marked 'signed in' and no session",
                    "a user opens it",
                    "the sign-in placeholder shows; other screens open without a session",
                ),
            ),
            (
                "flavors",
                "dev, staging and production builds",
                True,
                (
                    "the 3 build flavours (`dev`, `staging`, `production`)",
                    "each is built and installed side by side",
                    "each has its own app ID suffix, name and API address",
                ),
            ),
            (
                "app-identity",
                "app name, icon and bundle ID",
                True,
                (
                    "the app installed on 1 device",
                    "a user looks at the home screen",
                    "the agreed name and icon show; the bundle ID is the agreed one",
                ),
            ),
            (
                "theme",
                "theme from DESIGN.md tokens",
                False,
                ("the tokens in `DESIGN.md`", "any screen renders", "it uses the tokens only"),
            ),
            (
                "i18n",
                "translations setup",
                False,
                ("2 languages", "the device language changes", "every visible text follows"),
            ),
            (
                "storage",
                "local storage for settings and session",
                False,
                ("1 setting changed", "the app is closed and opened again", "the setting is kept"),
            ),
            (
                "permissions",
                "one way to ask for a permission",
                False,
                (
                    "a feature that needs 1 permission",
                    "it asks and the user declines",
                    "the app explains why first, and shows a clear state with a way to the "
                    "system settings when declined",
                ),
            ),
        ],
    },
    "desktop": {
        "title": "Desktop app skeleton",
        "items": [
            (
                "window",
                "main window with the shared layout; size and position kept",
                True,
                (
                    "the app started",
                    "the window is moved, resized to 900 x 600, and the app restarted",
                    "it opens in the shared layout at 900 x 600 in the same place",
                ),
            ),
            (
                "navigation",
                "moving between the views of the screen map",
                True,
                (
                    "the screen map",
                    "a user follows the 'Reached from' links from the start view",
                    "every view opens, and going back returns to the previous view",
                ),
            ),
            (
                "menus",
                "menu bar and keyboard shortcuts",
                True,
                (
                    "every view of the screen map",
                    "a user opens the menu",
                    "each view and `Settings`, `About` and `Quit` can be reached, with the "
                    "platform's usual shortcuts",
                ),
            ),
            (
                "states",
                "loading, empty and error states every view reuses",
                True,
                (
                    "a placeholder view whose work takes more than 1 s, has 0 items, or fails",
                    "the view opens",
                    "it shows the shared loading, empty or error state",
                ),
            ),
            (
                "settings",
                "settings view, stored per user",
                False,
                ("1 setting changed", "the app restarts", "the setting is kept"),
            ),
            (
                "file-dialogs",
                "one way to open and save files",
                False,
                (
                    "1 open and 1 save action",
                    "each is used, then cancelled",
                    "the system dialog shows; cancelling changes nothing",
                ),
            ),
            (
                "packaging",
                "an installer or bundle per target OS",
                False,
                (
                    "the target operating systems",
                    "`make package` runs",
                    "one installable package per target is produced and starts",
                ),
            ),
            (
                "auth-boundary",
                "sign-in boundary (placeholder)",
                False,
                (
                    "a view marked 'signed in' and no session",
                    "it opens",
                    "the sign-in placeholder shows",
                ),
            ),
        ],
    },
    "api": {
        "title": "API skeleton",
        "items": [
            (
                "routing",
                "versioned routes and one example resource end to end",
                True,
                (
                    "the service running in the dev environment",
                    "a client calls the example resource under `/v1`",
                    "it answers through every layer (route, validation, handler, storage) with "
                    "the documented response",
                ),
            ),
            (
                "validation",
                "request validation",
                True,
                (
                    "a request with a missing and a malformed field",
                    "it is sent",
                    "the service answers 400 with one entry per field in the shared error format",
                ),
            ),
            (
                "errors",
                "one error format (RFC 9457 problem details)",
                True,
                (
                    "any failing request, including an unknown route",
                    "the service answers",
                    "the body is `application/problem+json` with type, title, status, detail and "
                    "the request ID; no stack trace",
                ),
            ),
            (
                "auth-boundary",
                "sign-in boundary (placeholder middleware)",
                True,
                (
                    "a route marked protected and no credentials",
                    "it is called",
                    "the service answers 401 in the shared error format; open routes answer",
                ),
            ),
            (
                "config",
                "configuration from the environment",
                True,
                (
                    "1 required setting missing from the environment",
                    "the service starts",
                    "it stops at once and names the missing setting; no secret is logged",
                ),
            ),
            (
                "health",
                "health and readiness endpoints",
                True,
                (
                    "the service running, and later its database stopped",
                    "`/health` and `/ready` are called",
                    "`/health` answers 200; `/ready` answers 503 while the database is down",
                ),
            ),
            (
                "logging",
                "structured logs with a request ID",
                True,
                (
                    "1 request",
                    "it is handled",
                    "one structured log line carries the request ID, route, status and time; "
                    "no secret or personal data",
                ),
            ),
            (
                "database",
                "database connection and migrations",
                False,
                (
                    "an empty database",
                    "`make migrate` runs, twice",
                    "the schema is created once; the second run changes nothing",
                ),
            ),
            (
                "openapi",
                "API description generated from the code",
                False,
                (
                    "the running service",
                    "`/docs` is opened",
                    "the OpenAPI description lists every route, and CI fails when it is out of "
                    "date",
                ),
            ),
        ],
    },
    "cli": {
        "title": "Command-line skeleton",
        "items": [
            (
                "commands",
                "command and subcommand structure with help",
                True,
                (
                    "the tool installed",
                    "a user runs it with `--help`, and with an unknown command",
                    "help lists every command; an unknown command exits 2 with the usage line",
                ),
            ),
            (
                "config",
                "configuration from file, environment and flags",
                True,
                (
                    "1 setting with 3 values: in the config file, the environment and a flag",
                    "a command runs",
                    "the flag wins over the environment, the environment over the file",
                ),
            ),
            (
                "output",
                "text and JSON output",
                True,
                (
                    "the example command",
                    "it runs with and without `--json`",
                    "it prints readable text by default and valid JSON with `--json`",
                ),
            ),
            (
                "exit-codes",
                "documented exit codes",
                True,
                (
                    "a run that works, one that fails and one with a usage mistake",
                    "each finishes",
                    "they exit 0, 1 and 2, as the help says",
                ),
            ),
            (
                "logging",
                "verbosity flags; logs on stderr",
                False,
                (
                    "the example command",
                    "it runs with `-v` and with `-q`",
                    "more and less detail goes to stderr; stdout keeps only the output",
                ),
            ),
            (
                "errors",
                "one-line error messages",
                False,
                (
                    "a failing command",
                    "it fails",
                    "one line names what went wrong and what to do; the trace only with `-v`",
                ),
            ),
        ],
    },
    "worker": {
        "title": "Worker skeleton",
        "items": [
            (
                "runner",
                "worker that runs one example job",
                True,
                (
                    "the worker and the queue running",
                    "1 example job is queued",
                    "the worker runs it once and records the result",
                ),
            ),
            (
                "retries",
                "retries with backoff, then dead letters",
                True,
                (
                    "a job that fails every time and a limit of 3 retries",
                    "it runs",
                    "it is retried 3 times with growing waits, then moved to the dead-letter "
                    "queue with its error",
                ),
            ),
            (
                "idempotency",
                "safe re-runs",
                True,
                (
                    "the same job delivered 2 times",
                    "both deliveries run",
                    "the effect happens once",
                ),
            ),
            (
                "shutdown",
                "graceful shutdown",
                True,
                (
                    "1 job in progress",
                    "the worker is told to stop",
                    "it finishes the job, takes no new one, then exits",
                ),
            ),
            (
                "config",
                "configuration from the environment",
                True,
                ("1 required setting missing", "the worker starts", "it stops and names it"),
            ),
            (
                "schedule",
                "scheduled jobs from configuration",
                False,
                (
                    "1 schedule in the configuration",
                    "its time comes",
                    "the job is queued once per due time",
                ),
            ),
            (
                "metrics",
                "job metrics",
                False,
                (
                    "1 job that succeeds and 1 that fails",
                    "the metrics are read",
                    "done, failed and duration are reported per job type",
                ),
            ),
        ],
    },
    "library": {
        "title": "Library skeleton",
        "items": [
            (
                "api-surface",
                "public interface laid out; the rest private",
                True,
                (
                    "the package installed",
                    "a user imports it 1 time",
                    "only the documented entry points are public",
                ),
            ),
            (
                "versioning",
                "semantic versioning and a changelog",
                True,
                (
                    "a release after `1.0.0`",
                    "it is made",
                    "the version follows semantic versioning and the changelog names the changes",
                ),
            ),
            (
                "docs",
                "generated API documentation",
                True,
                (
                    "the public interface",
                    "the docs are built",
                    "every public entry point has a page with at least 1 example",
                ),
            ),
            (
                "examples",
                "a runnable example checked in CI",
                False,
                ("the example in `examples/`", "CI runs", "the example runs without error"),
            ),
        ],
    },
}


_SCREEN_RULE = (
    "a placeholder screen shows only its name and the features that will fill it",
    "opening the start screen shows its name, and no business data is saved",
)
# Per kind: the rule that keeps the skeleton free of business logic, with its worked example.
NO_LOGIC: dict[str, tuple[str, str]] = {
    "web": _SCREEN_RULE,
    "mobile": _SCREEN_RULE,
    "desktop": _SCREEN_RULE,
    "api": (
        "the example resource holds sample data only",
        "calling the example resource returns the sample record, and no business data changes",
    ),
    "cli": (
        "the example command prints sample output only",
        "running the example command prints the sample output and changes no business data",
    ),
    "worker": (
        "the example job does no business work",
        "the example job records its result, and no business data changes",
    ),
    "library": (
        "the entry points return sample values only",
        "calling an entry point returns its sample value and changes nothing",
    ),
}

_DEV = "start-up time with `make dev` ≤ 30 s on a developer machine, measured from the command to"
# Per kind: the start-up measure. A built app is timed from launch, not through the build.
STARTUP: dict[str, str] = {
    "web": f"{_DEV} the first screen",
    "mobile": f"{_DEV} the first screen on a device or emulator",
    "desktop": "start-up time of the built app ≤ 3 s on a developer machine, measured from "
    "launch to the first window",
    "api": f"{_DEV} the first answered request",
    "cli": "response time of `--help` ≤ 1 s on a developer machine, measured from the command "
    "to its exit",
    "worker": f"{_DEV} the worker taking its first job",
    "library": "import time of the package ≤ 1 s on a developer machine, measured in a new process",
}


# Added to every UI kind: they become core items when the project has mockups or a design set.
DESIGN_ITEMS: list[Item] = [
    (
        "components",
        "shared components built from the design set, every variant and state",
        False,
        (
            "the component files in `docs/design/components/` and the tokens in `DESIGN.md`",
            "a screen uses a shared component",
            "it renders the documented anatomy, variants and states, styled only through the "
            "token variables; no screen restyles it",
        ),
    ),
    (
        "catalogue",
        "a dev-only catalogue page showing every component in each variant and state",
        False,
        (
            "the app running in the dev environment",
            "the dev-only `catalogue` screen opens",
            "every shared component shows once per documented variant and state, and a "
            "production build does not include the screen",
        ),
    ),
]
THEME_ITEM: Item = (
    "theme",
    "theme from DESIGN.md tokens",
    False,
    (
        "the design tokens in `DESIGN.md`",
        "any screen renders",
        "colours, type, radii and spacing come from the tokens only",
    ),
)
for _kind in UI_KINDS:
    _keys = [i[0] for i in KINDS[_kind]["items"]]
    if "theme" not in _keys:
        KINDS[_kind]["items"].append(THEME_ITEM)
    KINDS[_kind]["items"] += [i for i in DESIGN_ITEMS if i[0] not in _keys]
DESIGN_CORE = ("theme", "components", "catalogue")


def design_of(
    base: Path, roots: list[Path] | None = None, tooling: dict[str, Any] | None = None
) -> dict[str, Any]:
    """What the project's design gives a UI skeleton: the design set (`DESIGN.md` with its
    library, in the project design set, else in a code root) and the mockups registered as
    assets. `has` is true when either exists. With a named design skill
    (`tooling.design_skill`), the components and screens are read from the skill's own
    library (`settings.library`), and `skill` names it. A set without library files
    (design-engine's core edition) gives the names in DESIGN.md's own indexes instead.
    `library` is the folder that holds the files, or None when DESIGN.md is all there is."""
    folders = [paths.design_set_dir(base), *(roots or [])]
    found = next((f for f in folders if (f / design_lib.DESIGN_FILE).is_file()), None)
    components: list[str] = []
    screens: list[str] = []
    tokens = False
    where: str | None = design_lib.DOCS
    skill = design_lib.skill_of(tooling) if design_lib.external(tooling) else None
    if found is not None:
        if skill:
            where = design_lib.library_of(found, skill)
            library = found / where
            comp_dir, screen_dir = library / "components", library / "screens"
        else:
            comp_dir, screen_dir = found / design_lib.COMPONENTS, found / design_lib.SCREENS
        components = sorted(p.stem for p in comp_dir.glob("*.md"))
        screens = sorted(p.stem for p in screen_dir.glob("*.md"))
        if skill and not components and not screens:
            components = design_lib.index_names(found, "Components")
            screens = design_lib.index_names(found, "Screens")
            where = None
        fm = frontmatter.parse((found / design_lib.DESIGN_FILE).read_text(encoding="utf-8")).fm
        tokens = bool(fm) and "UNKNOWN" not in str(fm)
    mockups = [a for a, _k, _p in design_lib.visual_assets(base) if a.startswith("ASSET-")]
    pictures = bool(mockups) or design_lib.has_mockups(base)
    return {
        "dir": str(found) if found else None,
        "design_md": found is not None,
        "tokens": tokens,
        "components": components,
        "screens": screens,
        "library": where,
        "mockups": mockups,
        "pictures": pictures,
        "has": bool(components) or pictures,
        "skill": skill,
    }


class SkeletonError(ValueError):
    """A skeleton request that cannot be carried out as given."""


# ----------------------------------------------------------------------------- apps and kinds


def _framework(values: dict[str, Any]) -> str:
    return str(values.get("framework") or "").strip().lower().replace(" ", "-")


def kind_of(layer: str, values: dict[str, Any]) -> str:
    """The kind of app a stack layer is; the owner can change it (`set --kind`)."""
    framework = _framework(values)
    if layer == "mobile" or framework in runapp.MOBILE:
        return "mobile"
    if framework in DESKTOP:
        return "desktop"
    if layer == "frontend":
        return "web"
    if framework in CLI:
        return "cli"
    if framework in WORKER:
        return "worker"
    return "api"


def apps(profile: dict[str, Any] | None) -> dict[str, str]:
    """Each code layer that is an app, with its detected kind."""
    layers = (profile or {}).get("layers") or {}
    return {
        layer: kind_of(layer, values or {})
        for layer, values in layers.items()
        if layer in APP_LAYERS
    }


def saved(data: dict[str, Any] | None) -> dict[str, Any]:
    return dict((data or {}).get("skeleton") or {})


def decision(data: dict[str, Any] | None) -> str:
    """`unanswered`, `yes`, `declined` or `deferred`."""
    return str(saved(data).get("decision") or "unanswered")


def questions(
    profile: dict[str, Any] | None,
    data: dict[str, Any] | None = None,
    design: dict[str, Any] | None = None,
) -> list[dict]:
    """Per app: its kind, then what its skeleton holds (core items first). In batches of five.
    With mockups or a design set, a UI app's shared components, catalogue and theme are
    proposed as core."""
    found = apps(profile)
    if not found:
        return []
    chosen = saved(data).get("apps") or {}
    out: list[dict] = [
        {
            "key": "skeleton",
            "q": "Set up a skeleton per app before the business features: the thinnest "
            "running app (layout, navigation, shared states and errors), no business logic? "
            f"Apps: {', '.join(f'{k} ({v})' for k, v in found.items())}.",
            "options": ["yes, one skeleton per app", "later", "no"],
            "default": 0,
        }
    ]
    for layer, kind in found.items():
        kind = (chosen.get(layer) or {}).get("kind") or kind
        out.append(
            {
                "key": f"kind:{layer}",
                "q": f"What kind of app is `{layer}`?",
                "options": [kind, *[k for k in KINDS if k != kind]],
                "default": 0,
            }
        )
        items = KINDS[kind]["items"]
        core = core_items(kind, design)
        seen = ""
        if design and design.get("has") and kind in UI_KINDS:
            seen = (
                f" Found: {len(design['mockups'])} mockup(s), "
                f"{len(design['components'])} "
                + ("component file(s)" if design.get("library") else "component(s) in DESIGN.md")
                + "; the skeleton builds the "
                "shared components close to them."
            )
        out.append(
            {
                "key": f"items:{layer}",
                "q": f"What should the {kind} skeleton of `{layer}` hold? Keep it to what the "
                "first milestone's features need." + seen,
                "options": [f"{key}: {label}" for key, label, _, _ in items],
                "default": [i for i, item in enumerate(items) if item[0] in core],
                "multi": True,
            }
        )
    for index, item in enumerate(out):
        item["batch"] = index // 5 + 1
    return out


def set_answers(
    data: dict[str, Any],
    profile: dict[str, Any] | None,
    decision_value: str | None = None,
    app: str | None = None,
    kind: str | None = None,
    items: list[str] | None = None,
    feature: str | None = None,
    design: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Save the owner's answers into `data` (the stack file) and return the skeleton block."""
    block = saved(data)
    found = apps(profile)
    if decision_value:
        if decision_value not in ("yes", "declined", "deferred"):
            raise SkeletonError("the decision is yes, declined or deferred")
        block["decision"] = decision_value
        if decision_value == "yes":
            stored = block.setdefault("apps", {})
            for layer, detected in found.items():
                entry = stored.setdefault(layer, {"kind": detected})
                entry.setdefault("items", core_items(entry["kind"], design))
    if app:
        if app not in found and app not in (block.get("apps") or {}):
            raise SkeletonError(f"`{app}` is not an app layer of the stack: {sorted(found)}")
        entry = block.setdefault("apps", {}).setdefault(
            app, {"kind": found.get(app, "api"), "items": []}
        )
        if kind:
            if kind not in KINDS:
                raise SkeletonError(f"kind is one of {', '.join(KINDS)}")
            if kind != entry.get("kind"):
                entry["items"] = core_items(kind, design)
            entry["kind"] = kind
        if items is not None:
            known = [key for key, *_ in KINDS[entry["kind"]]["items"]]
            unknown = [i for i in items if i not in known]
            if unknown:
                raise SkeletonError(
                    f"{', '.join(unknown)}: not an item of a {entry['kind']} skeleton; "
                    f"known: {', '.join(known)}"
                )
            entry["items"] = [k for k in known if k in items]
            entry["design_items"] = True  # the owner chose: a later draft adds nothing
        if feature:
            entry["feature"] = feature
        block.setdefault("decision", "yes")
    data["skeleton"] = block
    return block


def core_items(kind: str, design: dict[str, Any] | None = None) -> list[str]:
    """The items proposed for a kind; a UI app with mockups or a design set adds its theme,
    shared components and catalogue."""
    extra = DESIGN_CORE if design and design.get("has") and kind in UI_KINDS else ()
    return [key for key, _, core, _ in KINDS[kind]["items"] if core or key in extra]


def design_additions(entry: dict[str, Any], design: dict[str, Any] | None) -> list[str]:
    """A UI app drafted once mockups or a design set exist gets its theme, shared components
    and catalogue, even when its items were saved before the design arrived. Returns what was
    added, so the owner can drop any of it with `set --items`."""
    if not (design and design.get("has") and entry.get("kind") in UI_KINDS):
        return []
    if entry.get("design_items"):
        return []
    items = entry.setdefault("items", [])
    added = [k for k in DESIGN_CORE if k not in items]
    items += added
    entry["design_items"] = True
    return added


# Kinds that build nothing other features stand on.
ALONE = ("library",)
SHARED = {
    "web": "the API client, the layout and the shared states",
    "mobile": "the API client, the navigation and the shared states",
    "desktop": "the main window, the menus and the shared states",
    "api": "the error format, the request validation and the settings",
    "cli": "the settings, the output format and the exit codes",
    "worker": "the runner, the retries and the settings",
}
REGISTRY = ".metadata/id-registry.md"


def reserved(base: Path) -> dict[str, str]:
    """`{layer: FEAT-NNN}` for every app whose skeleton feature exists: a feature with
    `kind: skeleton`, or a live registry row with the alias `skeleton-<layer>`."""
    out = {row["app"]: feat for feat, row in features(base).items() if row["app"]}
    registry = base / REGISTRY
    if registry.is_file():
        for line in registry.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 3 or not re.fullmatch(r"(?:[A-Z][A-Z0-9]*:)?FEAT-\d{3}", cells[0]):
                continue
            if any(c in ("withdrawn", "superseded") for c in cells):
                continue
            for cell in cells:
                for alias in cell.split("|"):
                    found = re.fullmatch(r"skeleton-(\w+)", alias.strip())
                    if found:
                        out.setdefault(found.group(1), cells[0].split(":")[-1])
    return out


def foundation_pending(base: Path) -> list[dict[str, str]]:
    """FEAT-000 and each skeleton that is reserved but not written and accepted yet, with its
    state (`reserved` while it has no feature file). sw-craft asks the person whether to write
    them now or later; nothing waits for the answer (sw-craft, Steps)."""
    from kitlib import task_validation

    feats = {ids.FOUNDATION_FEAT: None} if _registered(base, ids.FOUNDATION_FEAT) else {}
    feats.update({feat: layer for layer, feat in sorted(reserved(base).items())})
    out = []
    for feat, layer in feats.items():
        doc = paths.feature_doc(base, feat)
        fm = frontmatter.parse(doc.read_text(encoding="utf-8")).fm if doc.is_file() else None
        status = str((fm or {}).get("status") or "") if doc.is_file() else "reserved"
        if status not in task_validation.APPROVED:
            row = {"feature": feat, "state": status or "draft"}
            if layer:
                row["app"] = layer
            out.append(row)
    return out


def _registered(base: Path, feat: str) -> bool:
    """The feature has a live registry row or a feature file."""
    if paths.feature_doc(base, feat).is_file():
        return True
    registry = base / REGISTRY
    if not registry.is_file():
        return False
    for line in registry.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0].split(":")[-1] == feat:
            return not any(c in ("withdrawn", "superseded") for c in cells)
    return False


def reserve_items(data: dict[str, Any], base: Path | None = None) -> list[str]:
    """`--item` values for `record.py accept-split --group foundation`: apps without a
    feature yet."""
    have = reserved(base) if base else {}
    out = []
    for layer, entry in (saved(data).get("apps") or {}).items():
        if not entry.get("feature") and layer not in have:
            title = KINDS[entry["kind"]]["title"]
            out.append(f"{title} ({layer})|skeleton-{layer}")
    return out


# ------------------------------------------------------------------------------- screen map


SCREEN_COLUMNS = ("Screen", "Route", "Reached from", "Milestone", "Signed in", "Features", "Mockup")


def screen_map_template(kind: str) -> str:
    where = "Route" if kind == "web" else "Route or view ID"
    return (
        "# Screen map\n\n"
        "Every screen the features need, and how the user moves between them. The skeleton "
        "builds each one as a placeholder inside the shared layout; each feature fills its own. "
        "The first row is the start screen. `Reached from` names screens of this table "
        "(comma-separated) or `start`. `Signed in`: yes or no. `Features`: the FEAT IDs that "
        "fill the screen. `Mockup`: an ASSET ID, or none.\n\n"
        f"<!-- {where} goes in the Route column. -->\n\n"
        "| " + " | ".join(SCREEN_COLUMNS) + " |\n"
        "| " + " | ".join("---" for _ in SCREEN_COLUMNS) + " |\n"
        "| <Home> | </> | start | <m1> | no | <FEAT-…> | <ASSET-… or none> |\n"
    )


def read_screen_map(path: Path) -> list[dict[str, str]]:
    rows = []
    header: list[str] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
            continue
        rows.append(dict(zip(header, cells, strict=False)))
    return rows


def check_screen_map(path: Path, milestones: list[str] | None = None) -> list[str]:
    """Problems with a screen map: missing columns or cells, placeholders left, duplicate
    routes, `Reached from` naming an unknown screen, screens not reachable from the start."""
    if not path.is_file():
        return [f"no screen map at {path.name}: write it from the brief and the mockups"]
    rows = read_screen_map(path)
    if not rows:
        return ["the screen map has no screens"]
    missing = [c for c in SCREEN_COLUMNS if c not in rows[0]]
    if missing:
        return [f"the screen map has no column {', '.join(missing)}"]
    problems = []
    names = {r["Screen"] for r in rows}
    routes: dict[str, str] = {}
    for row in rows:
        screen = row["Screen"] or "(no name)"
        for column in ("Screen", "Route", "Reached from", "Signed in"):
            if not row.get(column):
                problems.append(f"{screen}: {column} is empty")
        if any("<" in row.get(c, "") and ">" in row.get(c, "") for c in SCREEN_COLUMNS):
            problems.append(f"{screen}: a <placeholder> is still in the row")
        if row["Route"] in routes:
            problems.append(f"{screen}: route {row['Route']} is also {routes[row['Route']]}'s")
        routes.setdefault(row["Route"], screen)
        if row.get("Signed in", "").lower() not in ("yes", "no"):
            problems.append(f"{screen}: Signed in is yes or no")
        for source in _sources(row):
            if source != "start" and source not in names:
                problems.append(f"{screen}: reached from {source}, which is not in the map")
        if milestones is not None and row.get("Milestone") and row["Milestone"] not in milestones:
            problems.append(f"{screen}: milestone {row['Milestone']} is not a project milestone")
    reached = {r["Screen"] for r in rows if "start" in _sources(r)}
    if not reached:
        problems.append("no screen is reached from `start`")
    changed = True
    while changed:
        changed = False
        for row in rows:
            if row["Screen"] not in reached and set(_sources(row)) & reached:
                reached.add(row["Screen"])
                changed = True
    for row in rows:
        if row["Screen"] not in reached:
            problems.append(f"{row['Screen']}: cannot be reached from the start screen")
    return problems


def _sources(row: dict[str, str]) -> list[str]:
    return [s.strip() for s in row.get("Reached from", "").split(",") if s.strip()]


# ------------------------------------------------------------------------------------ feature


def feature_sections(
    layer: str,
    entry: dict[str, Any],
    feat: str,
    screens: list[dict[str, str]] | None = None,
    e2e: dict[str, Any] | None = None,
    foundation: str | None = None,
    design: dict[str, Any] | None = None,
    agents: bool = False,
) -> dict[str, str]:
    """The feature's canonical sections for one app's skeleton. `agents`: the app has an
    `AGENTS.md`, which must fit the code from now on. With a design set or mockups
    (`design_of`), a UI skeleton is built close to them: its layout, shared components and
    placeholder screens follow the design set, and each screen is compared with its mockup."""
    kind = entry["kind"]
    spec = KINDS[kind]
    chosen = [i for i in spec["items"] if i[0] in entry.get("items", [])]
    left = [i for i in spec["items"] if i[0] not in entry.get("items", [])]
    num = feat.split("-")[1]
    ui = kind in UI_KINDS
    styled = bool(ui and design and design.get("has"))
    comps = (design or {}).get("components") or []
    mocks = (design or {}).get("mockups") or []
    # Where the design set keeps its files; None: DESIGN.md holds the whole design.
    library = (design or {}).get("library", design_lib.DOCS)
    acs = []
    for n, (key, label, _, (given, when, then)) in enumerate(chosen, 1):
        if styled and key == "layout":
            given = "the app running in the dev environment, and the Layout of `DESIGN.md`"
            then = (
                "it shows inside the shared layout that `DESIGN.md` describes and the mockups "
                "draw: the same regions in the same order, sized and spaced with the tokens, "
                "and the navigation marks where the user is"
            )
        if styled and key == "components" and comps:
            given = (
                f"the {len(comps)} component files in `{library}/components/` "
                f"({', '.join(comps)}) and the tokens in `DESIGN.md`"
                if library
                else f"the {len(comps)} components in `DESIGN.md` ({', '.join(comps)}) and its "
                "tokens"
            )
        acs.append(
            f"### AC-{num}-{n} — {label[0].upper()}{label[1:]}\n\n- **Given** {given}\n"
            f"- **When** {when}\n- **Then** {then}\n"
        )
    if ui:
        n = len(acs) + 1
        look = (
            (
                "with its regions and components in the order its screen file in "
                f"`{library}/screens/` lists (without one, as its mockup arranges them), filled "
                if library
                else "with its regions and components in the order its mockup arranges them, "
                "filled "
            )
            + "with sample content, and the features that will fill it named"
            if styled
            else "shows its name and the features that will fill it"
        )
        acs.append(
            f"### AC-{num}-{n} — Every screen of the screen map exists as a placeholder\n\n"
            f"- **Given** the accepted screen map (`{SCREEN_MAP}`, {len(screens or [])} "
            "screens)\n- **When** the app runs in the dev environment\n"
            f"- **Then** each screen opens at its route inside the shared layout, {look}; it "
            "holds no business logic and no real data\n"
        )
    if styled and mocks:
        n = len(acs) + 1
        acs.append(
            f"### AC-{num}-{n} — Each screen with a mockup matches it\n\n"
            f"- **Given** each screen of the screen map with a mockup ({', '.join(mocks)})\n"
            "- **When** its placeholder is captured at the mockup's width and set beside it\n"
            "- **Then** the regions, their order, alignment and spacing match; every "
            "difference is listed in the evidence with 1 reason, and the owner accepts it\n"
        )
    if e2e:
        n = len(acs) + 1
        walk = "walks the screen map from the start screen" if ui else "calls the example"
        acs.append(
            f"### AC-{num}-{n} — A smoke test {walk}\n\n- **Given** the running app\n"
            f"- **When** `make e2e` runs ({e2e.get('tool')})\n"
            "- **Then** the smoke test passes, and fails naming the step when a screen or "
            "route is missing\n"
        )
    if agents:
        acs.append(
            f"### AC-{num}-{len(acs) + 1} — `AGENTS.md` matches the code\n\n"
            "- **Given** the folders of this app and the table 'Where things are' in its "
            "`AGENTS.md`\n- **When** both are compared in a fresh clone\n"
            "- **Then** every folder in the table exists and every folder with code is in the "
            "table; a folder this app does not need has no row, and no empty folder stands in "
            "for one\n"
        )
        if kind not in ALONE:
            acs.append(
                f"### AC-{num}-{len(acs) + 1} — The change map names every shared part\n\n"
                "- **Given** the parts of this app that two or more features use or will use, "
                f"such as {SHARED[kind]}\n"
                "- **When** a developer reads 'What a change reaches' in "
                "`docs/architecture.md`\n"
                "- **Then** each part has 1 row: its path, the direct users to check, read from "
                "the imports, and what is not touched; the map names code only, and an app "
                "without such a part has no such section\n"
            )
    screen_rows = "".join(
        f"| {r.get('Screen')} | {r.get('Route')} | {r.get('Reached from')} | "
        f"{r.get('Milestone')} | {r.get('Signed in')} |\n"
        for r in screens or []
    )
    items = entry.get("items", [])
    rule, example = NO_LOGIC[kind]
    rules = f"- The skeleton holds no business logic: {rule}. Example: {example}."
    if "auth-boundary" in items:
        rules += (
            "\n- Sign-in is a boundary only: the screens or routes marked 'signed in' show the "
            "sign-in placeholder (UI) or answer 401 (API) until the sign-in feature is built. "
            "Example: with no session, one marked 'signed in' "
            + ("shows the sign-in placeholder." if ui else "answers 401.")
        )
    startup = STARTUP[kind]
    if kind == "api" and "health" in items:
        startup = f"{_DEV} the first `/health` 200"
    states = (
        "States of each placeholder: default shows its name and the features that will fill it; "
        "loading, empty and error "
        + (
            "use the shared states."
            if "states" in items
            else "are not built here, because a placeholder loads no data."
        )
    )
    if styled:
        visuals = "".join(
            f"\n- {m} — reference for the layout and the placeholder screens it shows"
            for m in mocks
        )
        design_lines = (
            "\n\nDesign: "
            + (
                f"shared components {', '.join(comps)} "
                + (f"(`{library}/components/`)" if library else "(`DESIGN.md`)")
                if comps
                else "the shared components are documented before they are built "
                + (f"(`{library}/components/`)" if library else "(`DESIGN.md`)")
            )
            + "; layout and tokens in `DESIGN.md`."
            + (f"\n\nVisuals:{visuals}" if visuals else "")
        )
        states += design_lines
    return {
        "Goal": (
            f"As the team building `{layer}`, we want the thinnest running {kind} app, its "
            "frame without business logic, so that every business feature only fills in its "
            "own screens, endpoints or commands, and the owner can see the structure early."
        ),
        "Context": (
            f"App: `{layer}` ({kind}). Holds: {', '.join(k for k, *_ in chosen)}. "
            + (
                (
                    f"Design source: `DESIGN.md` and `{library}/` ({len(comps)} component "
                    f"files, {len((design or {}).get('screens') or [])} screen files)"
                    if library
                    else f"Design source: `DESIGN.md` ({len(comps)} components, "
                    f"{len((design or {}).get('screens') or [])} screens)"
                )
                + ", from the confirmed project design set that FEAT-000 brings in"
                + (f"; mockups {', '.join(mocks)} are references" if mocks else "")
                + ". The words decide where a picture differs. "
                if styled
                else ""
            )
            + (
                f"Built on {foundation} foundation (tooling, `make check`, `make dev`). "
                if foundation
                else ""
            )
            + "Thin on purpose: only "
            "what the first milestone's features need; the rest is added by the feature that "
            "needs it."
            + (f" Screens: `{SCREEN_MAP}` beside this feature, accepted with it." if ui else "")
        ),
        "Acceptance criteria": "\n".join(acs),
        "Business rules": rules,
        "Edge cases and error behavior": (
            "- An unknown route or command, a failing call and a missing setting each end in "
            "the shared error behaviour above, never a blank screen or a stack trace."
        ),
        "Non-functional": f"- NFR: {startup}.",
        "UI/UX": (
            "Screens (placeholders):\n\n| Screen | Route | Reached from | Milestone | "
            "Signed in |\n| --- | --- | --- | --- | --- |\n" + screen_rows + "\n" + states
            if ui and screen_rows
            else f"The screen map (`{SCREEN_MAP}`) lists every screen; each is a placeholder.\n\n"
            + states
            if ui
            else "None — this app has no user interface."
        ),
        "Out of scope": (
            "- Business logic and real data — reason: each business feature fills its own "
            "screens, endpoints or commands.\n"
            "- Real sign-in — reason: a business feature; the skeleton holds the boundary only.\n"
            + "".join(
                f"- {label[0].upper()}{label[1:]} — reason: added by the first feature that "
                "needs it.\n"
                for _, label, _, _ in left
            )
        ).rstrip(),
        "Dependencies and relations": (
            f"- Built on {foundation} (foundation)."
            if foundation
            else "None — the first feature of this app."
        ),
        "Open questions": "None — the skeleton is generated from the owner's answers.",
    }


def features(base: Path) -> dict[str, dict[str, Any]]:
    """Skeleton features of a scope: `{FEAT-NNN: {"app", "kind", "status"}}`."""
    out = {}
    for feature_doc in paths.feature_docs(base):
        fm = frontmatter.parse(feature_doc.read_text(encoding="utf-8")).fm or {}
        if fm.get("kind") == "skeleton":
            out[str(fm.get("id") or feature_doc.parent.name)] = {
                "app": str(fm.get("app") or ""),
                "kind": str(fm.get("app_kind") or ""),
                "status": str(fm.get("status") or ""),
            }
    return out


def unbuilt_for(
    base: Path, feat: str, skeletons: dict[str, dict[str, Any]] | None = None
) -> set[str]:
    """The unbuilt skeletons a feature is built on: those of the app layers its tasks touch, or
    every one while it has no tasks (skeleton.md, Built first)."""
    from kitlib import taskdoc

    text = taskdoc.text(base, feat)
    layers = layers_of_tasks(text) if text is not None else set()
    found = features(base) if skeletons is None else skeletons
    return {
        sk
        for sk, row in found.items()
        if row["status"] not in ("done", "shipped") and (not layers or row["app"] in layers)
    }


def built_layers(base: Path, feat: str = "") -> set[str]:
    """The app layers whose code is there, so every folder their `AGENTS.md` names must exist:
    the app of `feat` when it is the feature being checked, and the apps of the skeletons and
    the business features that are done. `*`: a done feature says no layer."""
    from kitlib import taskdoc

    out: set[str] = set()
    skeletons = features(base)
    for doc in paths.feature_docs(base):
        fm = frontmatter.parse(doc.read_text(encoding="utf-8")).fm or {}
        name = str(fm.get("id") or doc.parent.name)
        if name == ids.FOUNDATION_FEAT:
            continue
        if name != feat and str(fm.get("status") or "") not in ("done", "shipped"):
            continue
        if name in skeletons:
            out.add(skeletons[name]["app"] or "*")
        else:
            out |= layers_of_tasks(taskdoc.text(base, name) or "") or {"*"}
    return out


LAYER_TAG = re.compile(r"\[(backend|frontend|mobile|data|devops)\]")


def layers_of_tasks(text: str) -> set[str]:
    """The app layers a feature's tasks touch, from their `[layer]` prefixes."""
    return set(LAYER_TAG.findall(text))
