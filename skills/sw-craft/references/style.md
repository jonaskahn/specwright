# Offline drawing contract

## Runtime and files

Resolve all paths from the loaded skill directory, never the session working
directory. Run the absolute scripts/render_diagram.py with absolute input JSON
and approved output paths. Exit codes:

- **0** written. A `note:` line names something to weigh, such as lines that cross.
- **2** the input or the file is wrong. Nothing is written.
- **3** use a paragraph. Nothing is written.
- **4** written, but the drawing has faults a reader will see; each has a `fault:` line. Do not
  embed it. Shorten the text it names or split the picture in two, then render again.

Outputs can be .html or standalone .svg, with a .mmd sidecar only for er, flowchart,
gantt, journey, sequence, state, timeline and tree. No external renderer is invoked.
Files are individually atomically replaced, not a multi-file transaction.
An old .mmd is not deleted when a basename is reused for another type.

## Common JSON

A UTF-8 object supplies type, title (96 characters), actors (one to six unique names of 24
characters), nodes and optional edges. Each node has a local id (letter then
letters/digits/underscore, at most 24), label (32 characters), spec_ids (zero to three valid
qualified or local kit references, 36 combined visible characters) and optionally focal: true.
At most two nodes are focal: emphasis is an explicit editorial choice, never inferred from
which node has IDs. Edge from/to name nodes; label is explicit, at most 48.
Labels are data, never markup. No CSS, SVG coordinates, HTML or URLs come from
JSON. Numeric observations must be finite. New types reject unknown fields;
per-type references own the additions. Do not fabricate actors to bypass the
paragraph gate (fewer than five items and one actor). Keep source IDs literal.
Optional motion is auto (default), none, reveal or loop; see references/motion.md.

More optional fields change the drawing, never the facts. Leave them out unless the
automatic choice reads worse:

- `canvas`: auto (default), on or off. See the canvas rule below.
- `direction`: auto (default), right or down, for drawings with connectors.
- `refused` on a node: true or false, when the label alone does not show whether it is a refusal.
- `style`: one of the ten styles below, for this drawing only. `ink`: its colour in the style Ink.
- `object` on a node: the picture it gets in Objects, when the renderer picks a poor one from the
  label: sheet, person, people, screen, phone, form, list, calendar, clock, coin, card, parcel,
  truck, cart, tray, store, rules, gear, lock, mail, bell, chat, chart, search, question, bank, pin
  or stamp.
- `fact` on a node: a number the source states about it, which Bento draws small:
  `{"share": 50}` for half, `{"count": 2, "of": 5}` for two of five, `{"from": 8, "to": 14, "of": 30}`
  for day 8 to 14 of 30. Never estimate one; other styles show it in the data table only.

Template types are edited from shipped assets and checked; the JSON renderer rejects them.

## The title is the finding

`title` says what the reader should take away, as a sentence: "Finance decides; the customer
never waits for a phone call", not "Refund process". If no such sentence comes to mind, the
picture has no point yet: go back to the source or write a paragraph.

## Ten styles, one meaning

A style changes how pieces, areas and lines look. It never changes a word, an order or a fact, so
a picture can be redrawn in another style at any time and an accepted feature stays accepted.

| Style | Looks like | Suits |
|---|---|---|
| Field | white pieces on flat areas of the owner's colour | any project that wants a calm picture |
| Ticket | tickets with a coloured stub that names the owner | business apps with several roles |
| Manifest | strict document boxes, fixed-width type, ID and owner in a footer | money, health, audited work |
| Draft | thin technical drawing with dimension lines | APIs, platforms, infrastructure |
| Ink | one colour in different strengths | teams with one clear brand colour |
| Sketch | pen lines, a marker stroke behind each name | early ideas that will still change |
| Overprint | bold print colours with a slight shift | open-source and creative projects |
| Rail | thick coloured lines with stops, like a transport map | bookings, deliveries, long journeys |
| Bento | one board of tiles, small pictures of the numbers | products built on plans and limits |
| Objects | a small drawn object for each step | consumer apps, readers who are not technical |

**Who chooses.** The person does, freely, and can change their mind. The order is: `style` in the
drawing's JSON, then `diagrams.style` in project.yaml, then Field.

```yaml
diagrams:
  style: ink
  ink: "#0b7a4b"   # only for Ink; keep the quotes
```

`scripts/drawing_style.py` keeps that block: `show`, `recommend`, `preview`, `set STYLE`, `clear`,
`redraw` (each with `--help`). Choose once per project, at its first picture:

1. `show`. A style is there: draw, and ask nothing.
2. None yet: write the JSON of the picture, then run `recommend` and `preview <that JSON>`. Give the
   person the three picks with their reasons and the path of the page, which has this drawing in all
   ten styles. Say that all ten are free to choose.
3. `recommend` counts words in the briefs and features. You know the project better: put another
   style first when you can say why. When it says the text points to no style clearly, say so too.
4. Save the answer with `set STYLE`. Ink takes the primary colour of DESIGN.md when words can be read
   in it; `--ink "#rrggbb"` gives another.
5. The question holds nothing up. With `governance.flow: auto`, or with nobody there, take the style
   that `recommend` prints for an automatic run, save it with `set STYLE --auto`, draw on, and name it
   in the report with the command that changes it.

**A change later.** `set STYLE --redraw` draws every picture of the project again. No feature text
changes, so no change request is needed. A picture the new style cannot draw cleanly stays as it was
and is named (exit 4): shorten its text or give it a `style` of its own.

## What holds in every style

**Colour names an owner.** An actor, a zone, a team or a branch has one colour. The renderer picks it
from the kind of owner: customers and visitors, the product, staff, stored data, partners, and one
for whoever is left. The same name keeps its colour in every picture, so two pictures of one
feature can be read side by side. An owner's area carries the name; the piece shows its owner by a rim
in Field, the stub in Ticket, the footer in Manifest, the dimension line in Draft, the marker stroke
in Sketch, the line and its stops in Rail, and by its own colour in the rest. Ink has one colour, so
owners differ by its strength. Without areas a key names each colour. Colour is never picked for
variety, and a name or a mark always says the same thing as the colour.

**One mark for a refusal.** Refused, denied, blocked and taken away share one mark, and nothing else
wears it: stripes in Field and Manifest, a cross in Ticket, Draft, Sketch, Overprint, Rail and Bento,
a bar through the picture in Objects, a dotted outline in Ink.

**The canvas.** In Field, Ticket and the other styles with white pieces, a drawing without owner areas
gets one plain rounded canvas under it, in the owner's colour when everything belongs to one owner
and in neutral grey otherwise. Where owner areas already form the ground there is none, and charts
keep their own frame. No dots, grid lines, grain or gradient. `"canvas": "on"` or `"off"` overrides
the rule.

**Pieces and lines.** IDs sit with their piece, small. Lines turn at right angles; a dashed line goes
back. At most two focal pieces stand out. Rail and Objects have no boxes in drawings with connectors:
the words stand beside the mark. Bento packs a small flow without loops into one board and falls back
to lines when the board would lose an arrow.

**Type.** The reader's system typeface, in every style. No font is bundled or loaded, so Sketch is set
in normal type and Manifest in the system's fixed-width type.

## What gives a picture away as machine-made

Leave these out, also in a picture edited by hand:

- colour that means nothing: a different tint per box, a violet-to-blue blend, a glow;
- every box the same size and weight, in a neat row, whatever its part in the story;
- decoration: shadows, icons beside each name (in Objects the object is the piece, not an
  ornament), dotted paper, badges, rounded cards inside cards;
- small capitals with wide spacing, and headings that repeat the type ("Flow diagram");
- arrows without words, and boxes named Process, Service or Data;
- a legend for things that could carry their own name.

**Deletion test.** Take each element away in your mind: a piece, a line, a word, a colour. If the
reader would decide the same without it, delete it. If the whole picture goes this way, write the
paragraph.

## What the renderer checks

It draws several layouts, right and down, with areas stacked or side by side and refusals in line or
in a side lane, measures each finished drawing and keeps the best one. It looks for text wider than its
box, weak contrast in either theme, a label on a line, a box or another label, boxes that
overlap, a line through a box, a hidden arrowhead, and lines that cross. What no layout can
solve is reported with exit 4 or a note, never drawn in silence.

It cannot see whether the picture is true or worth having. Look at it in both themes before you
embed it.

## Theme owner

assets/theme.css owns the skin of Field and the base of every other style, which lays its own values
over it (`draw_look_boxes.py`, `draw_look_open.py`). Each self-contained shell and SVG embeds those
bytes; checks reject stale shells. Ground: --sw-bg, --sw-surface, --sw-canvas, --zone-1 to --zone-6,
--sw-refuse with --sw-stripe. Ink: --sw-ink, --sw-muted, --sw-line and the thin --sw-hair, --sw-edge, --sw-rule.
Meaning: --sw-focal, --sw-link, --sw-fail, --sw-ok, --sw-warn. Data: --series-1 to --series-5
(categories a colour-blind reader can tell apart; one series uses one colour), --ramp-1 to --ramp-5
(one hue for size, with matching --ramp-tx-N text). The dark theme has its own deep area colours
with near-black pieces. Both themes follow prefers-color-scheme and honour data-theme on the root.
Status marks have a shape each (circle ok, triangle fail, square stop, diamond running) and always
a word. System type only; no external fonts or images.

## Geometry and accessibility

One SVG per document has a title and description linked by aria-labelledby. Standalone SVG
has its namespace, inline stylesheet, a title row and every source ID; it never depends on HTML
CSS. The exact values and the connection list live once, in the data table under the picture in the
HTML page, which also links back to each node. Radial, set and quantitative types use their own
geometry, not arbitrary box-to-box arrows. The checks do not prove full WCAG conformance.

## Safety and review

Run absolute scripts/check_borders.py and scripts/check_offline.py paths on every
artifact. Both accept directories. Border findings are L-024; offline findings
reject active content and remote resources. The SVG namespace is metadata, not a
network request. The checker is a conservative lint, not a general sanitizer.
Inspect light/dark, narrow viewports, print and reduced motion; compare every
branch, quantity, date, cardinality and source ID with saved evidence.

## Every type

- Emphasis: name and position first, then a focal outline on at most two pieces.
- Keep branches, units and source IDs as the source has them. Dates, amounts, owners,
  cardinalities and approval come from the source, never from how the picture looks.
- Something unknown is written as unknown. Ask for the missing fact instead of drawing around it.
- Compare each piece that carries an ID with the draft before hand-off.
