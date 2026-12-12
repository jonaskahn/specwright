# Color palette

Values live in [DESIGN.md](../../DESIGN.md) (`colors`). Source: apple.com on 2026-12-12, its published `--sk-*` tokens and computed colours. The dark status tones are Apple system-dark values and approximate.

| role | light | dark | use |
|---|---|---|---|
| canvas | `#f5f5f7` | `#000000` | page background |
| surface | `#ffffff` | `#1d1d1f` | cards, rows, fields (solid); glass is a mix of this |
| sunken | `#e8e8ed` | `#0c0c0d` | segmented-control track, selected table row |
| ink / ink-2 / muted | `#1d1d1f` / `#424245` / `#6e6e73` | `#f5f5f7` / `#d2d2d7` / `#a1a1a6` | text, in order of emphasis |
| rule / rule-strong | `#d2d2d7` / `#86868b` | `#424245` / `#6e6e73` | outlines, field borders (rule-strong gives 3:1) |
| primary | `#0071e3` | `#2997ff` | main action, selection, focus |
| accent / need | `#f56300` / `#b64400` | `#f56300` / `#ff9f5a` | needs a person: accent for fills, need for text |
| ok | `#008009` | `#30d158` | done |
| danger | `#e30000` | `#ff6961` | blocked |
| link | `#0066cc` | `#2997ff` | links |

Rules: status always has a shape and a word. Muted text is not used on `sunken` (4.15:1); use ink-2 there. Increased contrast darkens rule, rule-strong and muted.

Contrast: rendered text in the main area, the panel and the validation-error state passes 4.5:1 in both themes (0 failures on 2026-12-12; checked by script in the session).
