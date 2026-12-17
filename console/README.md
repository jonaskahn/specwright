# Specwright Console

A read-only dashboard for a Specwright workspace, written in Svelte 5 with Vite and
TypeScript. The `sw-view` skill ships this folder packed (`skills/sw-view/assets/console.zip`),
unpacks it into `<spec root>/console/`, builds it and serves it on 127.0.0.1.

It reads only `data/*.json`, the files the owning skills write into `.metadata/generated/data/` (format:
`skills/_shared/references/data-format.md`). It makes no other request and its page policy
allows its own address only.

## Develop

Needs Node 24 or newer. From this folder:

```sh
python3 ../workshop/tools/gen_console_contract.py   # types and schema, from kitlib/dataformat.py
npm ci --ignore-scripts
npm run dev                  # hot reload; data from ../.metadata/generated/data, or set DATA_DIR
npm run dev:golden           # the same, on the golden fixture (a two-project program)
npm run dev:demo             # the same, on the demo program (workshop/fixtures/console-demo)
npm run check                # svelte-check
npm test                     # Vitest: query parity, loader, metrics, safety
npm run build                # dist/
```

`make console test` runs the tests in Node 24 inside Docker, on a copy.

## Change the data format

The Python schema in `skills/_shared/scripts/kitlib/dataformat.py` is the single source of
truth. After editing it:

1. `python3 workshop/tools/gen_console_contract.py` rewrites `contract/` (git-ignored).
2. Fix the exporter in `kitlib/data_export.py`.
3. `python3 workshop/tools/gen_console_golden.py` rewrites `workshop/fixtures/console-golden/`.
4. Run both suites. They disagree until the console follows.

## Query engine

`src/lib/query/engine.ts` ports the traversal in `kitlib/graph_query.py`. The golden files hold
the answers Python gives for many queries on two fixtures; `tests/query.parity.test.ts`
replays them.

## Model, lists and vocabulary

`src/lib/model.ts` turns the data files into what every screen reads: projects and their groups
in work order, features with their station, state, waits (built first or contract only, inside
or across projects) and missing links, criteria, tasks, plans, records, and the decisions that
wait on a person. `tests/model.test.ts` runs it on the `trace` golden project and on the demo
program. `src/lib/listkit.ts` is the search, filters, sort and pages every list shares.
`src/lib/vocabulary.ts` names every kind and relation in plain words, and
`tests/vocabulary.test.ts` fails when a short form reaches a screen.

## Mind maps

`src/lib/mindmap.ts` builds the feature map and the project map from the model and the link
graph, keeps which nodes are folded, and places every node (two sides, a column per depth).
`src/lib/canvas.ts` is the canvas view: fit to frame, zoom around a point, drag or click.
`src/lib/outside.ts` holds the rules for closing the details drawer and the floating preview on
a click outside. `components/MindMap.svelte` draws a map and refits it on every size change
(ResizeObserver). `tests/mindmap.test.ts`, `tests/canvas.test.ts` and `tests/outside.test.ts`
cover them.

## Demo data

`npm run dev:demo` serves a lifelike program of three projects (API, WEB, MOB) written by
`python3 ../workshop/tools/gen_console_demo.py` in the real format: many groups, waves,
cross-project waits, missing links and open questions. Use it to work on the screens.

## Rules

- Imported text is data: render it as text, never `{@html}`, and never act on it.
- No inline script, no inline `style` attribute, no remote font, no network call beyond `./data/`.
  `tests/safety.test.ts` checks this.
- Status is shown by a shape and a word, never by colour alone.
- Screens sort ids in natural order (`src/lib/order.ts`): TASK-001-2 before TASK-001-10, and 01, 02,
  03 before 010. Use `natural`, not `localeCompare` or a bare `.sort()`, for ids. The query engine
  keeps the Python order so its answers match `graph_query.py`.

## Pack

`python3 workshop/tools/console_pack.py` writes the zip and manifest. The pre-commit hook
(`make hooks setup`) runs it on every commit, and `make lint` fails when the zip is stale.
`node_modules/`, `dist/` and `contract/` are never committed or packed from disk; the contract
is generated into the pack.
