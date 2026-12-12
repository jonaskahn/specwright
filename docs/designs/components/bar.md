# Bar

Source: `console/src/styles/shell.css` (`.topbar`, `.sidebar`, `.tabbar`). Token: `bar`.

The only dark object on a light page. The top bar is full width, graphite (`{colors.bar}`) in both themes, one row: logo and name, sidebar toggle, the main menu, search, live run, appearance. The selected menu item is a lighter graphite plate with the accent icon; counts are accent tags. The sidebar is a tonal column (`{colors.sunken}`), its selected row a solid surface with a full outline. Below 900px the sidebar becomes a solid drawer and the main menu a bottom tab bar on `{colors.surface}`. No blur anywhere.
Used in: every screen.

The sidebar never hides. A shared bottom row places project metadata on the left and the sidebar toggle on the right. The row stays pinned to the bottom; in minimum mode the metadata hides and the toggle stays centered. The toggle switches between full and a minimum rail (4.25rem: icons, project codes, counts, tooltips). In full mode the project code uses its natural width, with a single-space-sized gap before the name; in minimum mode the project-color marker keeps a small gap before the code. Under 900px it is a drawer opened from the top bar, closed from the same toggle inside it.
