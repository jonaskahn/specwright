---
version: alpha
name: Specwright Console
description: A read-only dashboard for a Specwright workspace, in a spatial-glass language: flat canvas, solid content cards, translucent floating bars, capsule controls.
colors:
  primary: "oklch(52% 0.205 25)"
  canvas: "oklch(97.4% 0.005 265)"
  surface: "oklch(99.8% 0.002 265)"
  sunken: "oklch(95.2% 0.007 265)"
  on-surface: "oklch(20% 0.014 265)"
  on-surface-2: "oklch(35% 0.014 265)"
  muted: "oklch(47% 0.014 265)"
  rule: "oklch(92% 0.006 265)"
  rule-strong: "oklch(83% 0.01 265)"
  ok: "oklch(46% 0.13 150)"
  warn: "oklch(50% 0.13 55)"
  danger: "oklch(52% 0.21 27)"
  focus: "oklch(52% 0.17 255)"
  link: "oklch(48% 0.16 258)"
  canvas-dark: "oklch(14% 0.012 265)"
  surface-dark: "oklch(21% 0.013 265)"
  sunken-dark: "oklch(17.5% 0.012 265)"
  on-surface-dark: "oklch(96% 0.004 265)"
  on-surface-2-dark: "oklch(86% 0.006 265)"
  muted-dark: "oklch(74% 0.008 265)"
  rule-dark: "oklch(29% 0.01 265)"
  rule-strong-dark: "oklch(41% 0.012 265)"
  ok-dark: "oklch(78% 0.16 150)"
  warn-dark: "oklch(80% 0.14 70)"
  danger-dark: "oklch(72% 0.18 25)"
  focus-dark: "oklch(74% 0.13 255)"
  link-dark: "oklch(76% 0.12 258)"
typography:
  display:
    fontFamily: "-apple-system, SF Pro Text, Inter, sans-serif"
    fontSize: 34px
    fontWeight: 680
    lineHeight: 1.15
    letterSpacing: -0.03em
  heading:
    fontFamily: "-apple-system, SF Pro Text, Inter, sans-serif"
    fontSize: 20px
    fontWeight: 650
    lineHeight: 1.25
    letterSpacing: -0.015em
  body:
    fontFamily: "-apple-system, SF Pro Text, Inter, sans-serif"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 1.5
  figure:
    fontFamily: "-apple-system, SF Pro Text, Inter, sans-serif"
    fontSize: 40px
    fontWeight: 640
    lineHeight: 1
    letterSpacing: -0.04em
  mono:
    fontFamily: "ui-monospace, SF Mono, IBM Plex Mono, monospace"
    fontSize: 14px
rounded:
  sm: 8px
  md: 12px
  lg: 20px
  xl: 28px
  full: 999px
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
    rounded: "{rounded.full}"
    height: 36px
    padding: 16px
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.surface}"
    rounded: "{rounded.full}"
    height: 36px
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.lg}"
    padding: 16px
  glass-bar:
    rounded: "{rounded.full}"
    height: 56px
  pill:
    rounded: "{rounded.full}"
    padding: 11px
---

## Overview
Library: docs/designs/ · Status: confirmed 2026-12-12

Spatial glass for 2026, restrained. Two layers only: a solid content layer (cards, rows, tables) and a functional glass layer above it (top bar, sidebar, tab bar, menus, dialogs, preview panel). The canvas is flat, there are no gradients, and content never sits on glass. Controls are capsules; containers use concentric radii. Crimson stays the default accent because the logo sets it; the other seven accents remain user-selectable.

## Colors
Source: existing `console/src/styles/tokens.css` (hue family and accent set kept) · neutrals re-tuned to a cool 265° hue and re-checked for contrast on 2026-12-12. Light and dark each have their own neutral ramp; dark raises elevation by lighter surface tone. Eight accents (`red` default) are applied through `--accent`; the dark theme lightens the accent.

Details: [docs/designs/color-palette.md](docs/designs/color-palette.md)

## Typography
System UI face (SF on Apple, Inter elsewhere, bundled); IBM Plex Mono for ids. Body 15px, nothing below 12px, no tracked all-caps labels. Figures use tabular numerals.

Details: [docs/designs/typography.md](docs/designs/typography.md)

## Layout
Floating frame: 10px gap around a glass top bar and a glass sidebar (17.5rem), content max 92rem. Comfortable and compact density. Below 900px the sidebar is a drawer and the main menu becomes a floating tab bar.

Details: [docs/designs/layout.md](docs/designs/layout.md)

## Elevation & Depth
Content cards separate by a 1px ring and a faint shadow, not by blur. Glass surfaces (`--glass`, 24px blur, 1.8 saturation) add an inner top highlight and a ring. Pop surfaces (menus, dialogs, peek, preview) use `--glass-strong` and `--shadow-pop`. With `prefers-reduced-transparency` the glass becomes opaque; with `prefers-contrast: more` rings strengthen.

Details: inline

## Shapes
Capsule (`full`) for buttons, pills, fields, nav, segmented controls, bars. `lg` 20px for cards, `xl` 28px for the sidebar and floating sheets, `md` 12px for inner tiles and rows, `sm` 8px for list items.

Details: inline

## Components
| component | file | source | status |
|---|---|---|---|
| button | [components/button.md](docs/designs/components/button.md) | console/src/styles/components.css | built |
| glass-bar | [components/glass-bar.md](docs/designs/components/glass-bar.md) | console/src/styles/shell.css | built |
| card | [components/card.md](docs/designs/components/card.md) | console/src/styles/components.css | built |
| pill | [components/pill.md](docs/designs/components/pill.md) | console/src/styles/components.css | built |
| other (fields, lists, board, lanes, trace columns, preview, markdown) | code only | console/src/styles/*.css | restyled by token, not documented |

Status is `built`, not `verified`: contrast and overflow were audited by script on all routes, but no one has judged them in screenshots.

## Motion
| token | value |
|---|---|
| `--dur-micro` | 120ms |
| `--dur-short` | 220ms |
| `--dur-medium` | 360ms |
| `--ease-out` | cubic-bezier(0.16, 1, 0.3, 1) |
| `--ease-std` | cubic-bezier(0.32, 0.72, 0, 1) |

Operating screens: feedback only (press scale 0.97, thumb slide, drawer). Skeletons breathe instead of sweeping. `prefers-reduced-motion` removes all transitions.

Details: [docs/designs/motion.md](docs/designs/motion.md)

## Screens
| screen | file | source | status |
|---|---|---|---|
| home | [screens/home.md](docs/designs/screens/home.md) | #/home · console/src/routes/Home.svelte | built |
| decisions, work, features, feature, records, trace | none | console/src/routes/ | code only (restyled by token) |

## Do's and Don'ts
- Do: keep glass to bars, sidebar, menus and sheets; cards are solid.
- Do: use capsules for controls and a `Mk` shape plus a word for every status.
- Do: keep body text at 14px or more and labels at 12px or more.
- Don't: use gradients, glows, ambient color washes, or colored drop shadows.
- Don't: put glass on cards or list rows, or stack glass on glass.
- Don't: use tracked all-caps eyebrows, KPI rows with invented trends, or decorative blur.
- Don't: change the logo or its colors.
