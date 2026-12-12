# Layout

Full-bleed frame, no floating gaps: a 52px graphite bar (sticky), a tonal sidebar column (`--sidebar-w` 16.5rem, sticky, full height), and the page (`max-inline-size` 92rem, gutter 40px, 24px under 1024px). Panels touch nothing but their own outline; sections are spaced 40px apart.

- Breakpoints: 1240px (menu icons hide), 1100px (two-column grids collapse), 900px (sidebar becomes a drawer, main menu becomes the bottom tab bar, station rail wraps to three columns), 760px and 640px (lists and filters simplify).
- Density: `data-density="compact"` lowers control height to 2.125rem and rows to 2.5rem. Touch raises controls to 2.75rem.
- Spacing scale: 2, 4, 8, 12, 16, 24, 40, 64px.
- The preview panel and the details drawer are solid sheets flush with the right edge; the preview can dock, pushing the page.
- Home: station rail across the full width, then a main column (decision slip, next decisions, projects) beside a side column (open items, agents, recent activity).

## Modern layout pass (2026-12-12)
- **Fluid scale.** `--gutter`, `--section` and the page title (`--title`) use `clamp()` so spacing and type follow the window without jumps.
- **Container queries.** `.page` is a size container; Home, the feature page, the station rail and the stations track reflow by the page's own width (60rem, 46rem, 30rem), so folding the sidebar or docking the preview reflows them correctly. Project rows and the task tree each query their own container.
- **Master and detail.** On a feature page the right column is sticky under the bar and scrolls on its own, so Next step and Waits for stay in view while the long column scrolls.
- **Sticky controls.** The list filter bar sticks under the top bar on every list.
- **Home leads with a one-line summary** (features, decisions waiting, agents working) under the title.
- **Spring settle.** The details drawer, toast and preview panel arrive with a damping ~0.8 spring (`--ease-spring`, `spring()`); everything else stays critically damped. Taps scale to 0.99 on press, immediately.
- **Tracking.** Large type is tightened (-0.012em to -0.014em) and small text opened slightly (+0.006em).
