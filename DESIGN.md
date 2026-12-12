---
version: alpha
name: Specwright Console
description: A read-only dashboard for a Specwright workspace, as a work-order ledger. Graphite bar, tonal panels with full outlines, square-cornered controls, one crimson signal for what needs a person.
colors:
  primary: "oklch(52% 0.205 25)"
  canvas: "oklch(96.4% 0.004 250)"
  surface: "oklch(99.3% 0.002 250)"
  sunken: "oklch(93% 0.006 250)"
  bar: "oklch(20% 0.014 250)"
  on-surface: "oklch(21% 0.016 250)"
  on-surface-2: "oklch(36% 0.016 250)"
  muted: "oklch(46% 0.014 250)"
  rule: "oklch(89% 0.006 250)"
  rule-strong: "oklch(78% 0.01 250)"
  ok: "oklch(45% 0.12 155)"
  warn: "oklch(49% 0.12 75)"
  danger: "oklch(46% 0.2 36)"
  focus: "oklch(50% 0.17 255)"
  link: "oklch(46% 0.16 258)"
  canvas-dark: "oklch(16% 0.008 250)"
  surface-dark: "oklch(20.5% 0.009 250)"
  sunken-dark: "oklch(13% 0.008 250)"
  bar-dark: "oklch(11% 0.009 250)"
  on-surface-dark: "oklch(95% 0.004 250)"
  on-surface-2-dark: "oklch(84% 0.006 250)"
  muted-dark: "oklch(72% 0.008 250)"
  rule-dark: "oklch(28% 0.01 250)"
  rule-strong-dark: "oklch(40% 0.012 250)"
  ok-dark: "oklch(76% 0.15 155)"
  warn-dark: "oklch(80% 0.13 80)"
  danger-dark: "oklch(73% 0.17 38)"
  focus-dark: "oklch(74% 0.13 255)"
  link-dark: "oklch(76% 0.12 258)"
typography:
  display:
    fontFamily: "Archivo, Helvetica Neue, Arial, sans-serif"
    fontSize: 36px
    fontWeight: 760
    lineHeight: 1.08
  heading:
    fontFamily: "Archivo, Helvetica Neue, Arial, sans-serif"
    fontSize: 20px
    fontWeight: 720
    lineHeight: 1.2
  body:
    fontFamily: "Archivo, Helvetica Neue, Arial, sans-serif"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 1.5
  figure:
    fontFamily: "Archivo, Helvetica Neue, Arial, sans-serif"
    fontSize: 40px
    fontWeight: 760
    lineHeight: 1
  mono:
    fontFamily: "IBM Plex Mono, ui-monospace, monospace"
    fontSize: 14px
rounded:
  xs: 4px
  sm: 6px
  lg: 10px
  xl: 14px
spacing:
  xs: 8px
  sm: 12px
  md: 16px
  lg: 24px
  xl: 40px
components:
  button:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.sm}"
    height: 36px
    padding: 14px
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    rounded: "{rounded.sm}"
    height: 36px
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: 16px
  bar:
    backgroundColor: "{colors.bar}"
    height: 52px
  pill:
    rounded: "{rounded.xs}"
    padding: 9px
  station-rail:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: 12px
---

## Overview
Library: docs/designs/ · Status: confirmed 2026-12-12

A work-order ledger. Work moves through six stations (Shape, Spec, Review, Plan, Build, Done) and the console shows where it stands and what is waiting on a person. One graphite bar, a tonal sidebar and solid panels with full outlines; no glass, no blur, no gradients, no shadows on content. Corners are square-ish (6px controls, 10px panels). Crimson (the logo's colour) is spent only on what needs a person: the primary action, a decision waiting, the current station. Everything else is graphite and one status colour per meaning.

## Colors
Source: previous accent set and logo crimson kept · neutrals re-derived at hue 250 and contrast re-checked on 2026-12-12 · picked by the user ("refine"). The bar is graphite in both themes. Eight accents (`red` default) apply through `--accent`; the dark theme lightens the accent.

Details: [docs/designs/color-palette.md](docs/designs/color-palette.md)

## Typography
Archivo, one bundled variable face, used at normal width for text and at 84% width in heavy weights for headings, figures and the bar's name. IBM Plex Mono for ids and times. Body 15px, nothing below 12px, sentence case, no tracked all-caps labels.

Details: [docs/designs/typography.md](docs/designs/typography.md)

## Layout
Full-bleed: a 52px graphite bar, a 16.5rem tonal sidebar, and a page of at most 92rem. Home leads with the station rail across the full width. Comfortable and compact density. Below 900px the sidebar is a drawer and the main menu a bottom tab bar.

Details: [docs/designs/layout.md](docs/designs/layout.md)

## Elevation & Depth
Depth is tone, not shadow: canvas, then surface panels with a 1px outline, then sunken wells. Only sheets that float (menus, dialogs, details, preview) carry `--shadow-pop`. The sidebar is a tonal column, not a floating card.

Details: inline

## Shapes
`xs` 4px for tags, pills, kbd; `sm` 6px for buttons, fields, selectors and list rows; `lg` 10px for panels; `xl` 14px for dialogs. Status marks stay round or square by meaning.

Details: inline

## Components
| component | file | source | status |
|---|---|---|---|
| button | [components/button.md](docs/designs/components/button.md) | console/src/styles/components.css | built |
| bar | [components/bar.md](docs/designs/components/bar.md) | console/src/styles/shell.css | built |
| card | [components/card.md](docs/designs/components/card.md) | console/src/styles/components.css | built |
| pill | [components/pill.md](docs/designs/components/pill.md) | console/src/styles/components.css | built |
| task-tree | [components/task-tree.md](docs/designs/components/task-tree.md) | console/src/styles/components.css | built |
| station-rail | [components/station-rail.md](docs/designs/components/station-rail.md) | console/src/routes/Home.svelte | built |
| other (fields, lists, board, lanes, trace columns, preview, markdown) | code only | console/src/styles/*.css | restyled by token, not documented |

Status is `built`, not `verified`: contrast and overflow were audited by script on all routes, but no one has judged them in screenshots.

## Motion
| token | value |
|---|---|
| `--dur-micro` | 120ms |
| `--dur-short` | 200ms |
| `--dur-medium` | 320ms |
| `--ease-out` | cubic-bezier(0.16, 1, 0.3, 1) |
| `--ease-std` | cubic-bezier(0.32, 0.72, 0, 1) |

Operating screens: feedback only (press 1px, outline and fill changes, drawer, toast). Skeletons breathe instead of sweeping. `prefers-reduced-motion` removes all transitions.

Details: [docs/designs/motion.md](docs/designs/motion.md)

## Screens
| screen | file | source | status |
|---|---|---|---|
| home | [screens/home.md](docs/designs/screens/home.md) | #/home · console/src/routes/Home.svelte | built |
| decisions, work, features, feature, records, trace | none | console/src/routes/ | code only (restyled by token) |

## Anti-slop ledger
Signature: the station rail. The home screen opens on the six stations a feature passes, with a count at each, the blocked and waiting ones named under it.
Rejected: a row of KPI cards with trends (a station rail with real counts) · glass bars and capsules (a graphite bar and square-cornered controls) · Inter and the system face (Archivo, drawn narrow for headings) · a tinted "hero" decision card with a ring (a slip with a header strip) · one-sided dividers between rows (tonal zebra and full outlines) · accent colour on everything selected (graphite selection; crimson only for people).

## Do's and Don'ts
- Do: keep surfaces solid; separate by tone, spacing and full 1px outlines.
- Do: spend crimson only where a person must act.
- Do: pair every status with a shape and a word.
- Do: keep body text at 14px or more and labels at 12px or more.
- Don't: use blur, glass, gradients, glows, or shadows on content panels.
- Don't: use one-sided borders, stripes or underlines as dividers or indicators.
- Don't: use tracked all-caps eyebrows, KPI rows with invented trends, or decorative motion.
- Don't: change the logo or its colors.
