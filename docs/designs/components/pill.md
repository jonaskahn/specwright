# Chip and state

Source: pilot (`.chip`, `.state`, `.tag`, `.seg`). Tokens: `chip`, `segmented`.

- Chip: a pill filter with a count (Needs you, Blocked, Waiting on another project). Pressed fills with `{colors.primary}` (`aria-pressed`).
- Segmented control: a sunken pill track (3px padding) with a sliding thumb (a surface pill) under the pressed option. Used for project, density and view. Labels sit on `ink-2`, not muted.
- State: a shape mark plus a word, coloured by meaning: done green, in progress ink, not started muted, blocked red, needs you orange. Never colour alone.
- Tag: the project code in a dark pill.
Used in: delivery-room.
