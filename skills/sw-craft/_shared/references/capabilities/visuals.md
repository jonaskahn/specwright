# Visuals capability

Produces offline diagrams and illustration templates when a picture is justified, and
checks existing visuals before calling them current. Bundled inside `sw-craft`.

## Need check

Read sw-craft's references/illustration-need.md before drawing. A current illustration is
a no-op. Fewer than five items and one actor means use a paragraph; do not invent
actors to bypass the gate. No diagram creates policy or approval.

## Workflow triggers

Only sw-craft draws; the other skills read the pictures it made.

- Shape: render only when a process or context picture resolves a concrete ambiguity.
- Features: run illustration_check.py and act on the chip. Render and embed when the chip says a
  picture is needed: complex behavior, state transitions, meaningful UI relationships
  or a stale picture.
- Review: report the illustration chip. A warning does not block approval. Repair a
  stale picture within scope before the final hash.
- Any station: draw when the person asks for a picture (sw-craft references/draw-on-request.md).
- Plan (sw-forge) and publish (sw-ship) read the embedded pictures; they never draw. A picture
  they need goes back to sw-craft.

## Rendering

Select a type with sw-craft's references/type-picker.md and the matching
references/type-*.md entry. Run sw-craft's scripts/render_diagram.py with absolute JSON
and approved output paths. Draw .svg by default and embed it in the feature with
sw-craft's scripts/embed_diagram.py; .html is an optional companion for the exact data
table and local navigation, never the only file. Run sw-craft's scripts/check_borders.py and
scripts/check_offline.py on every artifact. Escape external text before putting it in
HTML. Generated diagrams are offline.
How pictures look is the person's choice, saved as `diagrams.style` in project.yaml: sw-craft's
scripts/drawing_style.py recommends, previews, saves and redraws (references/style.md).
Exit 4 means the drawing has faults a reader will see: shorten or split it before embedding.
