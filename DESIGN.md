---
version: alpha
name: Specwright Console
description: A read-only dashboard for a Specwright workspace, as a delivery room. Square feature cards in waves, a glass split panel for the selected feature and its decisions, Apple's neutral palette with blue for action and orange for what needs a person.
colors:
  canvas: "#f5f5f7"
  surface: "#ffffff"
  sunken: "#e8e8ed"
  on-surface: "#1d1d1f"
  on-surface-2: "#424245"
  muted: "#6e6e73"
  rule: "#d2d2d7"
  rule-strong: "#86868b"
  primary: "#0071e3"
  on-primary: "#ffffff"
  accent: "#f56300"
  need: "#b64400"
  ok: "#008009"
  danger: "#e30000"
  focus: "#0071e3"
  link: "#0066cc"
  canvas-dark: "#000000"
  surface-dark: "#1d1d1f"
  sunken-dark: "#0c0c0d"
  on-surface-dark: "#f5f5f7"
  on-surface-2-dark: "#d2d2d7"
  muted-dark: "#a1a1a6"
  rule-dark: "#424245"
  rule-strong-dark: "#6e6e73"
  primary-dark: "#2997ff"
  on-primary-dark: "#000000"
  accent-dark: "#f56300"
  need-dark: "#ff9f5a"
  ok-dark: "#30d158"
  danger-dark: "#ff6961"
  focus-dark: "#2997ff"
  link-dark: "#2997ff"
typography:
  display:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, system-ui, sans-serif"
    fontSize: 2rem
    fontWeight: 650
    lineHeight: 1.05
    letterSpacing: -0.022em
  heading:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, system-ui, sans-serif"
    fontSize: 1.0625rem
    fontWeight: 700
    lineHeight: 1.3
    letterSpacing: -0.008em
  body:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, system-ui, sans-serif"
    fontSize: 0.875rem
    fontWeight: 400
    lineHeight: 1.5
  caption:
    fontFamily: "-apple-system, BlinkMacSystemFont, SF Pro Text, Helvetica Neue, system-ui, sans-serif"
    fontSize: 0.75rem
    fontWeight: 600
    letterSpacing: 0.01em
rounded:
  sm: 0.5rem
  md: 0.875rem
  lg: 1.5rem
  xl: 1.875rem
  pill: 999px
spacing:
  xs: 0.375rem
  sm: 0.75rem
  md: 1rem
  lg: 1.5rem
  xl: 2.5rem
components:
  bar:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.pill}"
    height: 3.25rem
  button:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.on-surface}"
    rounded: "{rounded.pill}"
    height: 2.25rem
    padding: 1.125rem
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.on-primary}"
    rounded: "{rounded.pill}"
    height: 2.25rem
  feature-card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: 1rem
  chip:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.pill}"
    height: 2rem
  segmented:
    backgroundColor: "{colors.sunken}"
    rounded: "{rounded.pill}"
    padding: 3px
  split-panel:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.xl}"
    padding: 1.25rem
---

## Overview
Library: docs/designs/ · Status: confirmed 2026-12-12

A delivery room. A group of features (for example `refunds`) is laid out as square cards, one section per wave, across its projects. Selecting a card opens a split panel on the right with that feature's status, slip, open questions and waits; a second tab lists the group's decisions. The page is quiet: Apple's neutral greys, one blue for action and selection, orange only for what needs a person, red only for blocked. Glass is used on floating chrome only (top bar, toolbar, panel, toast); cards and rows stay solid so text keeps its contrast. Shapes are round: pill controls, 24px cards, a 30px panel.

The console's logic is unchanged: the six stations, the five moods (done, in progress, not started, blocked, needs you), decisions sorted blocking first, cross-project waits, and the fill, check on a copy, confirm flow with an Undo.

Pilot: [docs/designs/previews/pilot-delivery-room.html](docs/designs/previews/pilot-delivery-room.html) (the `refunds` group from `workshop/fixtures/console-demo`).

## Colors
Source: sampled from apple.com on 2026-12-12 (its published `--sk-*` tokens and computed colours); dark theme from apple.com's dark sections. The dark status tones (orange, green, red) are Apple system-dark values, not read from the page. Picked by the user ("look good").

Blue (`primary`) is for the main action, selection and focus. Orange (`accent`, text `need`) means a person must act. Red (`danger`) means blocked. Green (`ok`) means done. Status is never colour alone: each carries a shape and a word.

Details: [docs/designs/color-palette.md](docs/designs/color-palette.md)

## Typography
The platform system face (SF Pro on Apple devices). The real console may not load remote fonts. Body 14px, captions 12px at weight 600, headings tightened (-0.022em at 32px, -0.008em at 17px), small text opened (+0.01em). Sentence case; sizes in `rem` so the user's text size scales the layout.

Details: [docs/designs/typography.md](docs/designs/typography.md)

## Layout
Three columns: a 13.5rem nav, a fluid main column, a 24.5rem split panel. Under 1320px the panel drops below the main column; under 900px the nav is hidden and the page is one column. Comfortable and compact density. Cards are square (compact lets them grow to content).

Details: [docs/designs/layout.md](docs/designs/layout.md)

## Elevation & Depth
Glass for floating chrome: 50 to 56% surface mix, `blur(22px) saturate(1.7)`, a full 1px edge and a full inset highlight ring. Cards and rows are solid with a soft 1px shadow. Reduced transparency, increased contrast and no `backdrop-filter` all fall back to solid surfaces.

Details: inline

## Shapes
`sm` 8px for tags and kbd; `md` 14px for fields and list rows; `lg` 24px for cards and the toolbar; `xl` 30px for the panel; `pill` for the bar, buttons, chips and segmented controls. Cards are `aspect-ratio:1/1`.

Details: inline

## Components
| component | file | source | status |
|---|---|---|---|
| bar | [components/bar.md](docs/designs/components/bar.md) | pilot-delivery-room.html | planned |
| button | [components/button.md](docs/designs/components/button.md) | pilot-delivery-room.html | planned |
| feature-card | [components/card.md](docs/designs/components/card.md) | pilot-delivery-room.html | planned |
| chip and state | [components/pill.md](docs/designs/components/pill.md) | pilot-delivery-room.html | planned |
| split-panel | [components/split-panel.md](docs/designs/components/split-panel.md) | pilot-delivery-room.html | planned |

Status is `planned`: only the preview exists. `console/src/` still carries the previous work-order ledger. The pilot passed script checks (see the screen file); no person has yet judged it live.

## Motion
| token | value |
|---|---|
| press | scale(0.965), 80ms in, released on a spring |
| `--spring` | cubic-bezier(.3, 1.3, .5, 1), 450 to 500ms |
| thumb | 500ms spring slide of the segmented-control thumb |
| theme fade | 240ms colour ease |
| panel swap | 160ms cross-fade |
| toast | 7s with Undo |

Details: [docs/designs/motion.md](docs/designs/motion.md)

## Screens
| screen | file | source | status |
|---|---|---|---|
| delivery-room (group page: `#/work/<group>`) | [screens/delivery-room.md](docs/designs/screens/delivery-room.md) | docs/designs/previews/pilot-delivery-room.html | pilot confirmed |
| home, decisions, features, feature, records, trace | none | console/src/routes/ | planned (restyle by token) |

## Anti-slop ledger
Signature: the square feature card in waves beside a glass split panel. The card carries the feature's id, project, state word and shape, station pips and waits, and the panel answers decisions without leaving the page.
Rejected: a row of KPI cards with trends (cards are the features themselves) · a tall dense list (square cards in waves, a density switch) · near-black as the only accent (blue for action, orange for people) · glass on cards and rows (solid, so text keeps contrast) · one-sided dividers between rows (full outlines, tonal separation) · a hero decision card with a ring (a slip in the panel) · colour as the only status (shape and word on every state).
Conventions: pill controls, 24px cards, glass only on floating chrome, one blue action per view, orange only for people, red only for blocked.

## Do's and Don'ts
- Do: keep cards and rows solid; use glass only on the bar, toolbar, panel and toast.
- Do: pair every status with a shape and a word.
- Do: spend blue on the main action and selection, orange only where a person must act, red only for blocked.
- Do: show a copy-for-agent fallback and an Undo for any answer.
- Do: provide solid fallbacks for reduced transparency, increased contrast and reduced motion.
- Don't: use one-sided borders, stripes or underlines as dividers or indicators.
- Don't: use tracked all-caps eyebrows, KPI rows with invented trends, or decorative motion.
- Don't: render imported text as HTML, or add inline script or style, remote fonts or network calls to the real console.
- Don't: change the logo or its colours.
