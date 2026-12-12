# Motion

Tokens in [DESIGN.md](../../DESIGN.md#motion). Profile for every screen: operating, level 1 (feedback).

- Press: buttons move 1px down in 120ms.
- Hover and selection: outline and fill change over 120–200ms with `--ease-std`.
- Drawer, details and toast: translate over 200ms with `--ease-out`.
- Logo: rotates 45deg on hover (320ms), the only decorative move.
- Loading: skeletons breathe (opacity), no sweep.
- Live runs pulse by opacity.
- Svelte transitions and animations (helpers in `console/src/lib/motion.ts`, all through `ms()` so reduced motion zeroes them):
  - every page change: `arrive`, a 240ms rise and fade on the route, keyed by route and param;
  - view switches (Work by wave or status, Trace tabs, criteria and tasks as cards or table): `arrive` on the new view;
  - lists (ListKit cells, Home decisions and agents, lanes, board cards, trace items, sidebar groups): `animate:move` (`flip`) when a keyed row changes place, `arrive` or `soft` when it enters;
  - overlays: the search palette and action sheet fade in their backdrop and `drop` their panel; the appearance menu `drop`s; the preview panel `slideIn`s from the right; the details drawer re-`arrive`s its body when the item changes;
  - expanding a criterion or task: `fold` (`slide`); the sidebar's group lists `fold` too.
- Reduced motion: every transition and animation is off. No signature moment.
