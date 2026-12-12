# Layout

Floating frame: `--frame-gap` 10px around everything. Glass top bar (56px capsule, sticky), glass sidebar (`--sidebar-w` 17.5rem, sticky, radius xl), page content (`max-inline-size` 92rem, gutter 40px, 24px under 1024px).

- Breakpoints: 1240px (nav icons hide), 1100px (two-column grids collapse), 900px (sidebar becomes a drawer, main menu becomes the floating tab bar), 760px and 640px (lists and filters simplify).
- Density: `data-density="compact"` lowers control height to 2.25rem, rows to 2.5rem and card padding to 16px. Touch (pointer: coarse) raises controls to 2.75rem.
- Spacing scale: 2, 4, 8, 12, 16, 24, 40, 64px.
- The preview panel floats right (50vw by default) and can dock, pushing the page.
