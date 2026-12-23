# Draw on request

Pictures are for people. The person asks ("draw FEAT-004", "diagram the refund flow", "draw the
architecture"), from sw-start or here, and gets one picture, checked, then saved where they
want it. No chip is needed, and in the `agents` audience nothing is ever drawn unasked.

## 1. Find the target

`scripts/draw_request.py target <ref> --scope-root <project>`.

- A FEAT or AC reference: that feature, at its status.
- A group or milestone: a project picture across its features (feature map, gantt, timeline,
  dependency).
- Plain words: `_shared/scripts/graph.py find <words>`. One hit is that item; several are
  listed and the person picks, never you. No hit: a project picture.

The answer names the audience, what happens to the picture (`save`), the folder, the
pictures the feature already has and whether it can be embedded.

## 2. Type and title

A type the person named wins. Otherwise pick by the question the picture answers
(`references/type-picker.md`). Finish "After this picture the reader knows that ..." with the
person; it becomes the title (`references/style.md`). No sentence: ask what they want to see,
one question with options (limits: `_shared/references/stop-and-ask.md`).

A third picture of one feature: ask which of the two it replaces.

## 3. Style and render

A style the person named is for this picture only (`--style`). Otherwise the saved
`diagrams.style`; the project's first picture follows `references/style.md`, Who chooses.

Write the JSON in `.metadata/run/draw/` as `<FEAT-NNN|slug>.<type>.json`, with the AC and BR IDs
it shows in `spec_ids`, then render the `.svg` beside it with `scripts/render_diagram.py`.

- Exit 4: shorten or split, then render again.
- Exit 3 (one actor and fewer than five items): say so and offer the paragraph, or a wider
  picture (the whole flow, or the feature with its neighbours). Never add actors to pass.

Check it with `scripts/check_borders.py` and `scripts/check_offline.py`, then show the person
the picture's path.

## 4. Save

`scripts/draw_request.py save <file>.svg --to feature|project|<path> --scope-root <project>`.

| Target | `fusion` (`save: embed`) | `agents` (`save: ask`) |
| --- | --- | --- |
| A draft or in-review feature | `--to feature --feat FEAT-NNN --embed --alt "<what it shows, AC ids>"` | Ask: embed it in the feature, keep it beside the feature, save it at a path they name, or keep nothing |
| An accepted feature | `--to feature --feat FEAT-NNN`; ask whether a change request should embed it | Ask the same four; embed goes through a change request |
| A group, a milestone or the project | `--to project` (`analysis/diagrams/`) | Ask: `analysis/diagrams/`, a path they name, or keep nothing |

Keep nothing: the picture stays in `.metadata/run/draw/`, which git ignores; say so. A path
outside `.specwright/` is written only when the person named it. After an embed, run lint
(`_shared/scripts/sw_lint.py --gate review`) as after any picture change.
