# Design documents (DESIGN.md + docs/design/)

A UI codebase gets one design source that coding agents read before any UI work. It is offered
whenever the stack has a frontend, mobile or design layer. Writing every screen now
(`--design foundation`) also needs at least one mockup or image: an asset, or an image file
that came in under `inputs/sources/`. Without pictures only the design rules are written now
(`--design per-story`).

```text
DESIGN.md                        tokens + rules, then a Map of every file below
docs/design/components/<name>.md one file per component
docs/design/screens/<name>.md    one file per screen
docs/design/screens/images/      copies of the confirmed mockups (asset-NNN.png)
```

## DESIGN.md format

Follows the open DESIGN.md format (google-labs-code/design.md, version `alpha`): YAML tokens in
front matter (`name`, `colors`, `typography`, `rounded`, `spacing`, `components`; a reference is
`{colors.primary}`; a variant such as hover is its own entry, `button-primary-hover`), then prose
sections in this order: Overview, Colors, Typography, Layout, Elevation & Depth, Shapes,
Components, Do's and Don'ts. Any section may be left out. Specwright adds `## Map` last: a
`| File | What |` table listing every file under docs/design/ (paths relative to it). Prose says
what each value is for, not only the value.

## Component file

Sections: Purpose · Anatomy · Variants (each naming its token entry) · States (default, hover,
pressed, focus, disabled, loading, error as they apply, each with its visual change) · Usage
(when to use it, when not) · Do and don't.

## Screen file

The mockup image first, then: Purpose · Layout (regions top to bottom, how it adapts to narrow
widths) · Components (links to their files) · States (empty, loading, error, success as they
apply) · Navigation (where it comes from and goes) · Serves (the FEAT IDs it belongs to).

A screen file describes what the user sees. Behaviour, rules and validation belong to the
feature's story and acceptance criteria, never here.

## Isolated: everything needed is inside

- No CSS, JavaScript, markup, class, utility-class, file or framework name. Write the design,
  not the code: "8 px radius" or `{rounded.md}`, never a class.
- Every value is inline or a token reference. Every image is a copy in
  `docs/design/screens/images/`. No link leaves DESIGN.md and docs/design/, and nothing points
  into `.specwright/`. The set reads the same after a change of framework.

## Fill it without guessing

1. `foundation.py draft` writes the DESIGN.md skeleton (every value `UNKNOWN`) and copies each
   mockup into `docs/design/screens/images/`.
2. Read the mockups. Write a value only when the mockup or a user-supplied source (brand guide,
   Figma export, the user's words) shows it. A color read from a compressed picture is a guess:
   ask the user to confirm the palette, or raise a Q record and leave `UNKNOWN`.
3. One component file per component that appears on more than one screen or has states; one
   screen file per screen of a **confirmed** feature. A mockup screen no confirmed feature needs
   is not documented (a mockup is a hypothesis, not the requirement).
4. `foundation.py design-check --feat FEAT-000` must print no findings before review. It fails
   on any `UNKNOWN`, a Map row without its file or a file without its row, a missing section,
   code or framework words, and links or images outside the set.

## Screens now or per story

The owner picks when screens are written (`foundation.py set --design foundation|per-story`):

- `foundation`: the mockups cover the product; FEAT-000 writes every screen file now.
- `per-story`: FEAT-000 writes DESIGN.md (the design system: colours, type, shapes, states)
  and the shared components only. Use it when no mockup exists, or when the mockups do not
  cover the confirmed behaviours. Each later story with
  UI tasks names, in its plan's `## Design docs` section, the screen and component files its
  tasks add or update; the coding agent writes them in the same task, and
  `foundation.py design-check --dir <repo>` passes before the task is done.
