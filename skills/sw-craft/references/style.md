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

Three more optional fields change the drawing, never the facts. Leave them out unless the
automatic choice reads worse:

- `canvas`: auto (default), on or off. See the canvas rule below.
- `direction`: auto (default), right or down, for drawings with connectors.
- `refused` on a node: true or false, when the label alone does not show whether it is a refusal.

Template types are edited from shipped assets and checked; the JSON renderer rejects them.

## The title is the finding

`title` says what the reader should take away, as a sentence: "Finance decides; the customer
never waits for a phone call", not "Refund process". If no such sentence comes to mind, the
picture has no point yet: go back to the source or write a paragraph.

## Look: Field

White pieces lie on big, flat areas of colour. The area is the first thing seen, so it says the
most important thing: who owns this part.

**Colour names an owner.** An actor, a zone, a team or a branch gets one area colour. The renderer
picks it from the kind of owner: apricot for customers and visitors, blue for the product, green
for staff, sand for stored data, mauve for partners, mint for whoever is left. The same
name keeps its colour in every picture, so two pictures of one feature can be read side by side.
Owners that form no area of their own show as a rim around each piece, with a key above. Colour is
never picked for variety, and a name or a mark always says the same thing as the colour.

**One texture, one meaning.** Diagonal stripes on a rose rim mean refused, denied, blocked or taken
away. Nothing else is striped, dotted or patterned, so stripes are found at a glance.

**The canvas.** Without owner areas, white pieces would float on a white page, so the renderer lays
one plain rounded canvas under the whole drawing, in the owner's colour when everything belongs to
one owner and in neutral grey otherwise. Where owner areas already form the ground there is none:
a ground under a ground says nothing. Charts keep their own frame. The canvas is flat: no dots, grid
lines, grain or gradient. `"canvas": "on"` or `"off"` overrides the rule.

**Pieces and lines.** IDs sit inside the piece, small, under its name. Pills start and end,
hexagons ask, drums store. Lines turn at right angles with round corners; a dashed line goes back.
At most two focal pieces get a dark outline.

## What gives a picture away as machine-made

Leave these out, also in a picture edited by hand:

- colour that means nothing: a different tint per box, a violet-to-blue blend, a glow;
- every box the same size and weight, in a neat row, whatever its part in the story;
- decoration: shadows, icons beside each name, dotted paper, badges, rounded cards inside cards;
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

assets/theme.css owns the skin. Each self-contained shell and SVG embeds those bytes; checks
reject stale shells. Ground: --sw-bg, --sw-surface, --sw-canvas, --zone-1 to --zone-6, --sw-refuse
with --sw-stripe. Ink: --sw-ink, --sw-muted, --sw-line and the thin --sw-hair, --sw-edge, --sw-rule.
Meaning: --sw-focal, --sw-link, --sw-fail, --sw-ok, --sw-warn. Data: --series-1 to --series-5
(categories a colour-blind reader can tell apart; one series uses one colour), --ramp-1 to --ramp-5
(one hue for size, with matching --ramp-tx-N text). The dark theme has its own deep area colours
with near-black pieces. Both themes follow prefers-color-scheme and honour data-theme on the root.
Status marks have a shape each (circle ok, triangle fail, square stop, diamond running) and always
a word. System sans throughout; no external fonts or images.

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
