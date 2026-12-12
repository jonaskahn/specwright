# Color palette

Values live in [DESIGN.md](../../DESIGN.md) (`colors`) and `console/src/styles/tokens.css`. Source: existing palette, neutrals re-tuned to hue 265 on 2026-12-12.

| role | token | use |
|---|---|---|
| canvas | `--canvas` | flat page background |
| surface | `--surface` | cards, rows, tables (solid) |
| sunken | `--sunken` | code blocks, inset wells |
| on-surface / on-surface-2 / muted | `--ink`, `--ink-2`, `--muted` | text, in order of emphasis |
| rule / rule-strong | `--rule`, `--rule-strong` | dividers, field outlines |
| primary (accent) | `--accent` | actions, the current item, selection |
| ok / warn / danger | `--color-ok/warn/danger` | status, always with a shape and a word |
| focus | `--color-focus` | 2px focus ring |
| glass | `--glass`, `--glass-strong`, `--glass-thumb` | translucent bars, sheets, selected segment |

Accents: red (default, matches the logo), orange, amber, green, teal, cyan, blue, rose. Accent text on tints uses `color-mix(accent 78%, ink)` to hold 4.5:1. Project colors `--pc-0..5` identify projects. WEB's color was darkened to pass contrast.

Contrast: every text node on the six routes was checked in light and dark at 1440, 1100 and 390px (0 failures at last run).

History: 2026-12-12 neutrals moved from hue 250 to 265, glass layer tokens added, gradient washes removed.
