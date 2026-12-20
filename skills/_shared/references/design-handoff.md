# Design handoff (the named design skill draws, the lead checks)

A UI app needs pictures before people can confirm what they will get. The lead agent writes a
**brief**, hands it to one **design subagent**, and checks the **result** when it comes back.
The subagent may start its own subagents for any step. The lead only cares about the result.

**When `tooling.design_skill` names a skill, that skill draws. Always.** Nobody writes
DESIGN.md, a library file, a component, a screen or a preview by hand, and no task of a feature
or of a change request draws them. `foundation.py design-new` refuses, and the result check
refuses a result that the skill did not make.

**No subagent available or allowed** (the tool is missing, or the owner's rules forbid
subagents): run the same brief yourself in the main conversation. Load the named skill (Skill
tool) and run its mode on the brief, write only inside `allowed`, write the result JSON, and
check it with `result`. The brief's `say_without_subagent` says this. This is not a reason to
draw without the skill: if the skill cannot be loaded, stop and tell the owner.

An app with no UI layer (API, CLI, worker, library) skips all of this.

## Who draws

`foundation.py set --design-skill <name>|self` records who draws, in `tooling.design_skill`.

| Value | Who draws | Library |
| --- | --- | --- |
| a skill name, e.g. `design-engine` | that installed skill, run by the design subagent (or by the lead when no subagent can run) | FEAT-000's `foundation/` folder holds DESIGN.md; the library sits beside it, where `settings.library` says (design-engine: `docs/designs/`) |
| `self` | the design subagent itself, with the model's own skill | `docs/design/`, written as [design-docs.md](design-docs.md) says |
| (unset) | nobody yet: ask | - |

**Finding a skill.** When a UI layer is found and `design_skill` is unset, look at your own
installed skills for one that designs UI (names or descriptions about design, mockups, screens,
UI direction). If one is found, offer it. If none is found, suggest design-engine
(github.com/jonaskahn/design-engine) once, and say that any design skill works, or that
specwright can draw on its own (`self`). The user picks. Never install a skill.

## Where it runs

| Feature | Mode | What it makes |
| --- | --- | --- |
| FEAT-000 (foundation) | `system` | DESIGN.md tokens and rules, the shared components |
| FEAT-001.. (UI skeleton) | `shell` | the app frame only: navigation, header, empty page slots, from `screen-map.md` |
| a business feature with UI | `screens` | the screens this feature adds or changes |
| any of the above, after the user asks for changes | `redesign` | the same scope again, with the user's notes |
| any of the above, on request | `review` | a check of what was drawn against DESIGN.md; no new screens |
| a change request on a feature with screens | `redesign` | the changed screens, with the change as the notes, before the CR's tasks |

`shell` never draws business screens. Those wait for the feature that owns them. With a named
skill, `shell` and `screens` are refused until `system` has given FEAT-000 the skill's own
DESIGN.md (with its `settings:` block).

**A change request with screens.** `record.py change` and `chain.py draft --cr` print the design
step when the feature has screens: set the gate (`gate --set plan`), keep the change as the
owner's notes (`redesign --notes`), run `brief --mode redesign` through the skill, check the
`result`, `confirm`. The CR's tasks then build the confirmed design. Its plan waits for the
confirm (`chain.py gate plans --cr`).

## Does the feature wait for its design?

Decided per feature, from its context. Specwright suggests, the user decides, and the choice
is stored as `design_gate` in the feature's front matter
(`design_handoff.py gate --feat FEAT-NNN --set accept|plan|none --reason "..."`).

| `design_gate` | Meaning | Suggest when |
| --- | --- | --- |
| `accept` | the feature cannot be accepted until its design is confirmed | the screens are the point (a new flow, a form people will argue about) |
| `plan` | the feature can be accepted; the coding plan waits for the design | the rules are clear, only the look is open |
| `none` | no wait | no new screens, or a small change to an existing one |

`design` in front matter tracks the drawing: `pending` (asked for), `drawn` (result checked,
waits for the user), `confirmed`, `redesign` (the user asked for changes). These keys live in
front matter, so changing them never makes an accepted feature stale.

## The brief

`design_handoff.py brief --mode <mode> [--feat FEAT-NNN] [--notes "..."]` prints it as JSON.
Pass it to the design subagent whole, with its `say`: "You are the design subagent. Do the
brief. You may start your own subagents. Write only inside `allowed`. Finish with the result
JSON, and nothing else." With no subagent, follow `say_without_subagent` yourself.

| Key | Holds |
| --- | --- |
| `mode` | one of the modes above |
| `skill` | the design skill to use, or `self` |
| `skill_mode` | the mode to run the skill in, when it has modes (see below) |
| `feature` | id, title, and the feature file's path to read (none for `system`) |
| `context` | paths to read first: the vision, DESIGN.md, the screen map, the feature's stories and rules, existing mockups |
| `scope` | the screens to draw (names from the screen map or the feature), or the components |
| `notes` | the user's words for a redesign, verbatim |
| `rules` | the hard rules below; with a named skill, first "load and run the skill, draw nothing by hand" |
| `design_set` | named skill only: where DESIGN.md and the library live (FEAT-000's `foundation/`). Treat that folder as the project root for the skill; design-engine looks for DESIGN.md only at the repository root, `docs/` and `design/` |
| `allowed` | the only paths the subagent may write: the feature's `design/` folder and, for a named skill, `design_set`'s DESIGN.md and library |
| `result` | where to write the result JSON, and its shape |

**Rules every brief carries.**

- Draw what the spec says. Do not add features, steps or fields the spec does not have. When
  the spec is silent, choose, and list the choice under `assumptions`.
- Use the tokens and components in DESIGN.md. A new token or component goes under `asks`,
  not straight into DESIGN.md, unless the mode is `system`.
- No spec IDs, story numbers or source paths in design files.
- Pictures (PNG, or a static HTML preview) go in the library's screens or previews folder.
- Stop and put a question under `questions` rather than guess at something the user must decide.

**Skill modes.** For design-engine: `system` runs `sketch` (design only, no code), `shell` and
`screens` run `continue`, `redesign` runs `tune` with the notes, `review` runs `review`. For any
other skill, name the goal in plain words and let the skill choose. For `self`, follow
[design-docs.md](design-docs.md) and draw each screen as a static HTML preview.

## The result

The subagent writes one JSON file at the path the brief names:

```json
{
  "status": "done",
  "skill": "design-engine",
  "mode": "screens",
  "feature": "FEAT-004",
  "files": ["work/shop/FEAT-004/design/checkout.md"],
  "pictures": [{"screen": "Checkout", "path": "work/shop/FEAT-004/design/checkout.png"}],
  "asks": [{"kind": "token", "what": "colors.warning", "why": "late payment banner"}],
  "questions": ["Should a guest see saved cards?"],
  "assumptions": ["Coupon field is collapsed by default"],
  "checks": "design-check passed"
}
```

Paths are relative to the project folder. Before any code exists, a feature's own pictures live
in its `design/` folder; the foundation feature's design system lives in its `foundation/`
folder (DESIGN.md and the library beside it). `status` is `done`, `needs_input` (questions
block the rest) or `failed` (say why in `checks`).

`skill` names the skill that made the files, and must match `tooling.design_skill`.

`design_handoff.py result --feat FEAT-NNN --file <result.json>` checks it: `skill` matches,
every path inside `allowed`, every picture present, every scoped screen covered. With a named
skill it also runs `check_external` on the design set in every mode: DESIGN.md carries the
skill's `settings:` block (a set with none, or with specwright's own `## Map`, was written by
hand and is refused), is confirmed, and indexes every scoped screen. It registers each picture as a
`mockup` asset, sets `design: drawn` and `mockups: [ASSET-NNN, ...]` in the feature's front
matter, and prints the questions and asks. Then the lead shows the user the pictures and asks:
confirm, or redesign with notes.

- Confirm: `design_handoff.py confirm --feat FEAT-NNN`.
- Redesign: `design_handoff.py redesign --feat FEAT-NNN --notes "..."` keeps the user's words
  in the feature's `design/` folder; the next `brief --mode redesign` carries them.

## Several features at once

Use `batch.py start --round design`: one design subagent per feature, each held to its own
paths, the same way the features round works ([parallel-writers.md](parallel-writers.md)).
