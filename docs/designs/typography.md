# Typography

Tokens in [DESIGN.md](../../DESIGN.md). Body face is `-apple-system` / SF Pro Text, with bundled Inter as the fallback; ids and code use `ui-monospace` / SF Mono with bundled IBM Plex Mono. No remote fonts (the page policy forbids them).

| role | size | weight | notes |
|---|---|---|---|
| display (page title) | 2.125rem | 680 | tracking -0.03em, balanced wrap |
| figure | 2.5rem | 640 | tabular numerals, tracking -0.04em |
| heading | 1.25rem | 650 | section titles |
| title | 1.0625rem | 620 | card titles |
| body | 0.9375rem | 400 | 1rem on touch |
| small | 0.875rem | | `--text-sm` |
| caption | 0.8125rem | | `--text-xs`; floor is 12px anywhere |

Headings wrap with `text-wrap: balance`. Group labels are sentence case, not tracked caps (the keyword tags in acceptance criteria keep a short caps tag).
