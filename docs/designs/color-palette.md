# Color palette

Values live in [DESIGN.md](../../DESIGN.md) (`colors`) and `console/src/styles/tokens.css`. Source: the previous palette's accent set and logo crimson kept; neutrals re-derived at hue 250 (graphite) on 2026-12-12 for the work-order ledger direction.

| role | token | use |
|---|---|---|
| canvas | `--canvas` | page background |
| surface | `--surface` | panels, rows, dialogs (solid) |
| sunken | `--sunken` | sidebar, panel headers, code, wells |
| on-surface / on-surface-2 / muted | `--ink`, `--ink-2`, `--muted` | text, in order of emphasis |
| rule / rule-strong / field | `--rule`, `--rule-strong`, `--color-field` | panel outlines, dividers between tones, control outlines |
| bar | `--bar`, `--on-bar`, `--bar-muted` | the graphite top bar, same in both themes |
| primary (accent) | `--accent` | the primary action, a decision waiting, the current station |
| ok / warn / danger | `--color-ok/warn/danger` | status, always with a shape and a word |
| focus, link | `--color-focus`, `--link` | focus ring, links |

Accents: red (default, the logo's crimson), orange, amber, green, teal, cyan, blue, rose. Crimson is spent only where a person must act; everything else is graphite. Project colors `--pc-0..5` identify projects and are darker in light so their prefixes pass 4.5:1.

Contrast: every text node on the six routes, light and dark at 1440 and 390px, passes (0 failures on 2026-12-12; script in the session, rerun after any token change).

History: 2026-12-12 spatial-glass neutrals (hue 265, glass tokens) replaced by graphite neutrals (hue 250), the bar token added, glass tokens removed. Light danger darkened to 46% for 4.5:1 on tinted fills.
