# Design documents (DESIGN.md + docs/design/)

A UI codebase gets one design source that coding agents read before any UI work. It is offered
when the stack has a frontend, mobile or design layer. The `self` route writes it in the
project design set (`design/`, [design-handoff.md](design-handoff.md), Design is BA work);
FEAT-000 copies it into the repository unchanged. Writing every screen now
(`--design foundation`) also needs at least one mockup or image: an asset, or an image file
under `inputs/sources/`. Without pictures, only the design rules are written now
(`--design per-feature`).

```text
DESIGN.md                        tokens + rules, then a Map of every file below
docs/design/components/<name>.md one file per component: role, behaviour, states, CSS, rules
docs/design/screens/<name>.md    one file per screen: its components in order, how it looks
docs/design/screens/images/      copies of the mockups, as reference pictures only
```

When a design skill is chosen (`foundation.py set --design-skill`), a design subagent draws
the set and each feature's screens (`design-handoff.md`). A named skill keeps its own library
layout; `self` writes the layout below.

**The words are the design.** A coding agent builds from the text and the tokens. A mockup is a
picture drawn before the feature was confirmed. It sits at the end of a screen file as a
reference. Where it and the text disagree, the text is right.

## DESIGN.md format

Follows the open DESIGN.md format (google-labs-code/design.md, version `alpha`): YAML tokens in
front matter (`name`, `colors`, `typography`, `rounded`, `spacing`, `components`; a reference is
`{colors.primary}`; a variant such as hover is its own entry, `button-primary-hover`), then prose
sections in this order: Overview, Colors, Typography, Layout, Elevation & Depth, Shapes,
Components, Do's and Don'ts. Any section may be left out. `## Map` comes last: a
`| File | What |` table of every file under docs/design/ (paths relative to it). Prose says
what each value is for, not only the value.

In CSS a token is a custom property named after it: `{colors.primary}` is
`var(--color-primary)`, `{rounded.md}` is `var(--rounded-md)`, `{spacing.md}` is
`var(--spacing-md)`.

## Component file

`foundation.py design-new --component <name> --dir <repo>` writes the skeleton. Sections, in
this order:

| Section | Holds |
| --- | --- |
| Role | What it is for; where it is used and where it is not. |
| Anatomy | Its parts in order (icon, label, helper text); which are optional. |
| Variants | Each variant, when to pick it, its token entry in DESIGN.md. |
| States | default, hover, focus, pressed, disabled, loading, error as they apply, each with what changes to the eye. |
| Behaviour | What happens on click, tap and keyboard; focus order; long text; narrow widths; motion with its duration. |
| Style | A `Part · Property · Token` table (colours included), then the component's plain CSS in a fenced `css` block. |
| Rules | Do and do not; contrast, target size and label for accessibility. |

The CSS is plain: no preprocessor, no framework, no utility class. Colours, radii and
spacing appear only as token properties (`var(--color-primary)`), never as a value. A changed
token then changes every component. Example:

    ## Style

    | Part | Property | Token |
    |---|---|---|
    | fill | background | `{colors.primary}` |
    | label | color | `{colors.on-primary}` |

    ```css
    .button {
      background: var(--color-primary);
      color: var(--color-on-primary);
      border-radius: var(--rounded-md);
      padding: var(--spacing-sm) var(--spacing-md);
    }
    .button:disabled { opacity: 0.5; }
    ```

## Screen file

`foundation.py design-new --screen <name> [--image <file>] --dir <repo>` writes the skeleton.
Sections, in this order:

| Section | Holds |
| --- | --- |
| Purpose | What the user comes here to do. |
| Layout | The regions top to bottom; how they adapt to narrow widths. |
| Components | A numbered list **in the order they appear**: the component (linked to its file), its variant, what it shows, its region. |
| Look | How the screen looks, in words: what stands out first, density, alignment, spacing rhythm, where colour is used. |
| States | empty, loading, error, success as they apply, each with what is shown. |
| Navigation | Where the user comes from and where each action leads. |
| Reference | Optional and last: the mockup picture, with the line that it is a reference only. |

Example:

    ## Components

    1. [App bar](../components/app-bar.md), with back arrow, title "Checkout" — header.
    2. [Order line](../components/order-line.md), one per cart item — summary.
    3. [Text field](../components/text-field.md), card number, then expiry and code side by side — form.
    4. [Button](../components/button.md), primary, "Pay now", full width — action bar.

A screen file describes what the user sees. Business rules and validation belong in the
feature's business rules and acceptance criteria, never here. A screen with no mockup has no
Reference section and is still complete.

## Isolated: everything needed is inside

- No JavaScript, markup, utility class, code file or framework name. No CSS outside a
  component's fenced `css` block. The set reads the same after a framework change.
- Every colour is a token. Every image is a copy in `docs/design/screens/images/`. No link
  leaves DESIGN.md and docs/design/.
- No specification item ID (FEAT, TASK, AC), and nothing that points into the spec folder. The
  design belongs to the product.

## Fill it without guessing

1. `design_handoff.py brief --mode system` writes the DESIGN.md skeleton (every value
   `UNKNOWN`) in `design/` and copies each mockup into `docs/design/screens/images/`.
2. Read the confirmed experience rules and the mockups. Write a value only when one of them, or
   a user-supplied source (brand guide, Figma export, the user's words), shows it. A color read
   from a compressed picture is a guess. Ask the user to confirm the palette, or raise a Q
   record and leave `UNKNOWN`.
3. One component file per component that appears on more than one screen or has states
   (`foundation.py design-new --component`); one screen file per screen of a **confirmed**
   feature (`design-new --screen`). Both write in `design/` unless `--dir` names another folder. Do not document a mockup screen that no confirmed feature needs (a
   mockup is a hypothesis, not the requirement). Describe the screen in words first; add the
   picture last.
4. `foundation.py design-check` must print no findings before the set is confirmed. It fails
   on any `UNKNOWN`, a Map row without its file or a file without its row, a missing section,
   a component without its CSS block, a colour value or an unknown token in that CSS, a screen
   whose components are not a numbered list or whose picture is not last, framework words, an
   item ID, and links or images outside the set.

## Screens now or per feature

The owner picks when screens are written (`foundation.py set --design foundation|per-feature`):

- `foundation`: the mockups cover the product; the `system` run writes every screen file now.
- `per-feature`: the `system` run writes DESIGN.md (the design system: colours, type, shapes,
  states) and the shared components only. Use it when no mockup exists, or when the mockups
  do not cover the confirmed behaviours. Each later UI feature's `screens` run adds its
  screen files to `design/`. Its plan's `## Design docs` names the files its tasks copy into
  the repository; no task writes them. `foundation.py design-check --dir <repo>` passes before
  the task is done.
