# Layout

Grid areas: `bar` across the top, then `nav` (13.5rem), `main` (fluid) and `panel` (24.5rem).

- Top bar: a floating glass pill, sticky at 0.625rem, with the logo, search (⌘K) and the theme toggle.
- Nav: Console links, then the group list with the current group marked NOW and a count of decisions waiting.
- Main: breadcrumbs, page title with a previous and next group control, a sticky glass toolbar (search, project pills, chips for Needs you, Blocked and Waiting on another project, a density switch, a Cards or Table switch), then one section per wave.
- Cards: `repeat(auto-fill, minmax(11.75rem, 1fr))`, square. Compact density uses `minmax(10rem, 1fr)`, lets the card grow to its content and shows one wait.
- Panel: sticky under the bar, scrolls on its own. Tabs "This feature" and "Decisions".
- Breakpoints: 1320px (panel moves below main), 900px (nav hides, one column). Mobile at 390px has no horizontal overflow.
- Spacing: 0.125, 0.25, 0.375, 0.5, 0.625, 0.75, 1, 1.25, 1.5, 2, 2.5rem.
- Table view: rows as separate full-outline pills, 4px apart.
