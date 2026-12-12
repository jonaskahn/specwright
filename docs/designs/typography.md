# Typography

Tokens in [DESIGN.md](../../DESIGN.md). One bundled variable face, Archivo (weight 100–900, width 62–125%), drawn two ways: body text at normal width, headings, figures and the bar's name at 84% width in heavy weights, like signage. Ids, times and code use bundled IBM Plex Mono. No remote fonts (the page policy forbids them). Inter is removed.

| role | size | weight / width | notes |
|---|---|---|---|
| display (page title) | 2.25rem | 760 / 84% | balanced wrap |
| figure | 2.5rem | 760 / 78% | tabular numerals, station counts |
| heading | 1.25rem | 720 / 84% | section titles |
| title | 1.0625rem | 700 / 84% | card titles |
| body | 0.9375rem | 400 / 100% | 1rem on touch |
| small | 0.875rem | | `--text-sm` |
| caption | 0.8125rem | | `--text-xs`; floor is 12px anywhere |

Sentence case everywhere; no tracked all-caps labels. Headings use `text-wrap: balance`, body `pretty`.
