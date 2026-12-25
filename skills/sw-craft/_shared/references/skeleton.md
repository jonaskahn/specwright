# Skeleton: the frame each app's business features live in

FEAT-000 foundation sets up how the team works: tooling, `make check`, `make dev`, CI,
AGENTS.md, and no product code. A **skeleton** is the thinnest running version of one app,
with no business logic: layout and navigation, shared screen states, API client and error
format, health endpoint or command structure. Each business feature then fills in only its own
screens, endpoints or commands. The skeletons are **part of the foundation**: one feature per
app, reserved right after FEAT-000. Reserved at setup they take FEAT-001, FEAT-002 …; later, the
next free IDs. Either way they are built before the business features that need them. Script: `_shared/scripts/skeleton.py`
(library: `kitlib/skeleton.py`).

| | Foundation | Skeleton | Business feature |
| --- | --- | --- | --- |
| Holds | tooling, gate, conventions | the app's frame, shared parts | one outcome for a user |
| How many | one per codebase (FEAT-000) | one per app (FEAT-001, FEAT-002 …) | many |
| Group | `foundation`, always first | `foundation`, beside FEAT-000 | the owner's groups |
| Product code | none | frame only, no business logic | yes |

## By kind of app

`skeleton.py questions` detects each app layer's kind from the locked stack (`frontend` →
web, or desktop for Tauri, Electron, GPUI and the like; `mobile` → mobile; `backend` → api,
or cli or worker by framework); the owner may change it.

- **web**: layout, navigation between the screens of the screen map, 404 and error pages,
  shared loading / empty / error states, one API client, sign-in boundary; optional: theme
  from DESIGN.md, translations, notices.
- **mobile**: navigation, shared states, API client with offline handling, sign-in boundary,
  dev / staging / production builds, app name, icon and bundle ID; optional: deep links,
  theme, translations, local storage, a way to ask for permissions.
- **desktop**: main window with layout (size and place kept), views of the screen map, menus
  and shortcuts, shared states; optional: settings, file dialogs, packaging, sign-in boundary.
- **api**: versioned routes with one example resource end to end, request validation, one
  error format (RFC 9457), sign-in boundary, configuration from the environment, health and
  readiness, structured logs with a request ID; optional: database and migrations, OpenAPI.
- **cli**: commands with help, configuration from file, environment and flags, text and JSON
  output, exit codes; optional: verbosity, one-line errors.
- **worker**: a runner with one example job, retries and dead letters, safe re-runs,
  graceful shutdown, configuration; optional: schedules, metrics.
- **library**: public interface, versioning, generated docs; optional: a checked example.

Every UI kind also offers **theme** (from `DESIGN.md` tokens), **components** (the shared
components of the design set, every variant and state) and **catalogue** (a dev-only
`catalogue` screen that shows each component in each variant and state).

With an `AGENTS.md`, every skeleton also proves that the file matches the code: each folder it
names exists, and each folder with code is in its table. `foundation.py repo-check --dir <repo>
--feat FEAT-001` checks both. Correct the file, or build the folder when the app needs it; an
empty folder made to pass the check is not allowed.

The skeleton builds the parts that many features use, so it also writes the first **change
map**: the table "What a change reaches" in `docs/architecture.md`.

| If you change | Also check | Not touched |
| --- | --- | --- |
| `src/shared/api/client.ts` | every `src/features/<name>/api.ts`, `src/app/login/page.tsx` | `src/shared/ui/` |
| `src/app/layout.tsx` | every page in `src/app/`, `e2e/smoke.spec.ts` | the API calls |

- One row for each part that two or more features use, or will use. A part of one feature gets
  none, and an app without such a part drops the section.
- "Also check" names the direct users, read from the imports in the code. "Not touched" names
  what people would wrongly expect.
- The map names code. How something looks stands in `DESIGN.md` only.
- Several apps: each has its own map. What crosses two apps stands in `docs/integration.md`.
- Existing code: start with the shared parts the first feature touches. Nobody maps an old
  repository in one go.

`skeleton.py map-check --dir <repo>` compares the map with the code: each row is whole, no part
stands twice and every path exists. `hints` lists parts that two or more features import and that
have no row. A hint is no error: the script reads the text of the imports, so it can't see a part
that is only injected, and it may name one that needs no row. Look, then decide.

Core items are proposed. Keep it **thin**: only what the first milestone's features need.
The first feature that needs a left-out item adds it (the feature's Out of scope says so).
Every chosen item becomes an acceptance criterion a test can prove.

## Close to the design (web, mobile, desktop)

With mockups or a design set, a UI skeleton is the product's real frame, not a bare one.
`skeleton.py` reads the project design set (`DESIGN.md` and its library in `design/`, drawn on
the BA line, `design-handoff.md`) and the mockups registered as assets (`status` shows both):

- **theme, components and catalogue become core**, and `draft` adds them to an app whose items
  were saved before the design arrived (`added` in its output). An owner who chose the items
  with `set --items` keeps the choice.
- **The layout** follows the Layout of `DESIGN.md` and what the mockups draw: the same regions
  in the same order, sized and spaced with the tokens.
- **Each placeholder screen** shows its regions and components in the order its screen file
  lists (without one, as its mockup arranges them: design-engine's core edition keeps the whole
  design in DESIGN.md and writes no screen files), with sample content and no business logic.
- **Each screen with a mockup is compared with it**: captured at the mockup's width and set
  beside it. The evidence lists every difference with its reason, and the owner accepts each.
- The feature's `assets:` lists the mockups and its UI/UX cites each, so review sees them.

**A UI skeleton draws its frame only.** With a design skill chosen, a design subagent draws
the shell from the screen map (`design_handoff.py brief --mode shell`): navigation, header,
empty page slots. It waits for the project design set, never for FEAT-000; business screens
wait for the feature that owns them (`design-handoff.md`).

The words decide where a picture differs. **Mockups but no component files yet**: `status`
and `draft` say to first document the parts the mockups repeat (app bar, navigation, page
header, buttons, fields, cards, lists or tables, dialogs, notices, empty and error states) in
the project design set (`self`: `foundation.py design-new --component <name>`, then
`design-check`; a named skill: `design_handoff.py brief --mode system`), then draft again.
Without any design, the skeleton stays thin: placeholders show their name only.

## Sign-in is a boundary

The skeleton marks which screens (`Signed in: yes` in the screen map) or routes need a
signed-in user and shows the sign-in placeholder (UI) or answers 401 (API). Real sign-in,
sessions and accounts are a business feature.

## The screen map (web, mobile, desktop)

`work/foundation/FEAT-NNN/screen-map.md`, beside the feature: every screen the features need, in
one table: Screen, Route (or view ID), Reached from (screens of the table, or `start`),
Milestone, Signed in (yes / no), Features (the FEAT IDs that fill it), Mockup (ASSET ID or
none). Write it from the agreed brief, the accepted split and the mockups; never invent a
screen no feature needs. `skeleton.py screens-check FEAT-NNN` refuses placeholders, empty
cells, duplicate routes, unknown sources, unknown milestones and screens that cannot be
reached from the start. The owner accepts the screen map with the feature: it is their first
review of the product, not the tooling. Then `draft` again so the feature's UI/UX lists the
screens.

## When

1. **Offered with the foundation** (sw-start step 6, or sw-forge when the owner deferred the
   foundation and sets it up there), once the stack is locked: `skeleton.py
   questions` — yes / later / no, then per app its kind and items (limits: `stop-and-ask.md`). Save with
   `skeleton.py set --yes|--later|--no` and `set --app <layer> --kind <k> --items a,b,...`.
   `--later` means: ask for it at any time. Skip it when already decided. Never decide for the owner.
2. **Reserved at once, with the foundation** (sw-start step 6; after a deferral, sw-craft), right
   after FEAT-000 and before any product split: `skeleton.py reserve` prints the `record.py accept-split --group
   foundation --item '<title>|skeleton-<layer>' ...` command; run it with `--dry-run`, then
   for real. One feature per app, FEAT-001, FEAT-002 … in a new project; in a project that
   already has features, the next free IDs (nothing is renumbered).
3. **Drafted**: `skeleton.py draft --app <layer>` writes the feature (`kind: skeleton`, `app:
   <layer>`). sw-craft drafts, never sw-start. A skeleton **without a user interface** (api, cli,
   worker, library) is drafted first in sw-craft's next run, before any business feature. A **UI skeleton** (web, mobile, desktop) is drafted right after the first product
   split, when its screens are agreed: the draft writes the screen map template; fill it,
   `screens-check`, `draft` again, then review and accept as usual. `skeleton.py status` names
   what is waiting and when.
4. **Business features never wait.** The foundation group comes first in the Dev line only:
   the business groups' features, accepts and tasks are written whether or not FEAT-000 and the
   skeleton features are accepted, built or even drafted. A skeleton feature is accepted and
   given tasks like any other, but no BA gate reads it, with no exception (`kernel.md`,
   Gates; design: `design-handoff.md`). sw-craft only asks whether to write them now or
   later (`skeleton.py status`, `ask`).
5. **Built first**: only business **plans** wait. sw-forge recommends the foundation group
   (FEAT-000, then the skeletons) before any business feature, whatever its milestone. A
   business feature's plan waits for the skeleton of each app layer its tasks touch
   (`[frontend]`, `[backend]`, …), and for every unbuilt skeleton while it has no tasks yet.
   A UI skeleton's own plan waits for the confirmed project design set. When a skeleton is
   built, "see it now" lets the owner click through every screen of the screen map.

## Existing code

When the app already exists, the skeleton covers only the gaps: read the code first
(sw-craft as-is), drop every item the app already has (`skeleton.py set --app <layer>
--items ...`), and say in the feature's Context what is adopted as it is. Decline it when the
app already has its whole frame: `skeleton.py set --no`.
