# sw-craft — detailed procedure

Screens, routes and doc headings found here are evidence of how things work today, never the
structure of the new analysis (`references/discover.md`, "Sources are material").

Load only when a step in SKILL.md is unclear or a script errors.

## Code roots
- `roots` lists registered roots and detected candidates (the repo the workspace sits in;
  neighbouring folders with build files, including one level down for monorepos).
- `roots --add ../shop-api ../shop-web` stores them in the manifest as paths relative to the
  project folder. Code is read-only evidence; no script writes there.
- A root that disappears is reported (`exists: false`), never silently dropped.

## Inventory
- For root documents, existing plans and reconciliation before or after setup, first follow
  `references/repository-context.md`. `discover` asks for consent unless `--confirm-scan` is
  passed after the user's choice; output is paginated, read-only and never an accepted link.
- Names and pointers only: endpoints (Spring, Nest, Express, FastAPI/Flask, Django, Go, file
  routes), screens (file routes, React/Vue routes, Flutter screens), entities (JPA, Prisma,
  Django, SQLAlchemy, SQL), tests (names), doc headings (sources, docs folders in roots).
- Candidates group names sharing a keyword across kinds. They are a map, not evidence.
- Large repos: files over 300 KB and generated folders are skipped; at most 20,000 files.

## Errors
- `cite` exit 2: wrong root name, path outside the root, or lines out of range.
- `check` findings: status/confidence words, missing CODE cites for done/partial/divergent,
  divergent without a Q, stale cites (the code changed: re-read and re-cite), intended without
  a source.

## Existing workspaces
A project with specs adopts code the same way: register roots, then analyse the named feature.
The analysis file sits beside the specs; sw-craft turns it into version 1 or a change.
All rows need owner confirmation, including done/high rows. `confirm` refuses without
`--confirmed-by-owner`; pass it only for the currently displayed analysis after an explicit yes.
