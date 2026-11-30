---
name: sw-draw
description: Decides whether a story needs a picture and draws it offline as an SVG embedded in the story: picks one of the diagram types (flowchart, state, sequence, swimlane, journey, ER and more), renders it from a JSON spec that cites the story's criteria and rules, checks borders and offline use, and embeds it. Use when asked to draw, diagram or illustrate a feature or flow, when sw-spec reaches its illustration step, or when an illustration chip says a picture is needed or stale. Do NOT use for writing criteria (use sw-spec) or for mockups and UI design.
---

# sw-draw

Draw only what helps someone understand the story. A picture restates the criteria and rules;
it never adds a fact of its own.

Rules: `_shared/references/kernel.md` (read once per session). Artifacts follow
`_shared/references/agent-style.md`.

## Writes

`diagrams/FEAT-NNN.<type>.json` and `.svg` (optional `.html` companion), the picture line in the
story's UI/UX Visuals (through `scripts/embed_diagram.py`, which restamps the hash), and the
illustration dismissal in front matter.

## Steps

1. `scripts/illustration_check.py FEAT-NNN` and act on the chip (`references/illustration-need.md`):
   `needs illustration` → draw; `check illustration` → draw the smallest fitting type or dismiss
   with one line of reason (`--dismiss "reason"`); `illustrated` → embed what is `not embedded:`
   and fix `image not found:`; `no illustration` → keep the paragraph and stop.
2. Pick one type that answers the reader's question (`references/type-picker.md`; behaviour first:
   `references/semantic-patterns.md`), then read its `references/type-<type>.md`.
3. Write `diagrams/FEAT-NNN.<type>.json` with the story's AC and BR IDs in `spec_ids`; render with
   `scripts/render_diagram.py <json> <svg>` (exit 3: keep the paragraph; `--list-types`).
4. `scripts/check_borders.py` and `scripts/check_offline.py` on the SVG; fix until clean.
5. `scripts/embed_diagram.py FEAT-NNN <svg> --scope-root <project> --alt "<what it shows, AC ids>"`.
   At most two pictures per story, each answering a different question. An approved story is
   never edited: `embed_diagram.py` refuses (exit 3); report the path, embedding goes through a CR.

## Finish

Loaded by sw-spec: return to sw-spec's next step (card, lint). Asked directly: run
`_shared/scripts/finish.py --skill sw-draw --subject "<FEAT-NNN> picture" --cwd <project>` and act
on `handoff.mode` as every skill does.

## Load only when

| Need | File |
| --- | --- |
| When a picture is needed, the chip, dismissals | references/illustration-need.md |
| Choosing a type | references/type-picker.md; references/semantic-patterns.md; references/type-*.md |
| Drawing contract, offline rules, motion | references/style.md; references/motion.md |
| A step above is unclear or a script errors | references/style.md; scripts/render_diagram.py --help |
