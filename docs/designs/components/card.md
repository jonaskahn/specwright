# Feature card

Source: pilot (`.card`). Token: `feature-card`.

A square (`aspect-ratio:1/1`) solid surface, `{rounded.lg}`, a 1px edge, a soft shadow, one `button` with `aria-pressed`. Content top to bottom: project tag and id, the state (shape plus word), the title, station pips (done, current and ahead), the waits (a cross-project wait is bold, a met one is green), and the task count. Selected: a 3px `{colors.primary}` outline with a 2px offset. `.need` tints the fill orange and uses an accent border; `.block` has a 2px red border. Compact density drops the square, shows one wait and tightens padding. In Table view the same data shows as full-outline pill rows. Do not nest cards.
Used in: delivery-room.
