# Delivery room

Route `#/work/<group>` (replaces the current group page) · preview `docs/designs/previews/pilot-delivery-room.html` · status pilot confirmed 2026-12-12.

Structure: floating glass bar, nav with groups, breadcrumbs, title with previous and next group, sticky glass toolbar, wave sections with square cards or a table, a sticky glass split panel. Components: bar, button, feature-card, chip, split-panel.
Data: the `refunds` group, 14 features across API, MOB and WEB in Wave 1 and Wave 2, four decisions (`API:Q-002` blocking), from `workshop/fixtures/console-demo`.
States: normal, empty, loading (preview-only "Sample state" select), compact, table, dark, 1180px (panel below), mobile 390px, inline validation, checked on copy, answered with Undo.
Motion: operating, springs on touch.
Logic kept: stations, five moods, decisions blocking first, cross-project waits, fill then check then confirm, imported text as text.
Checked 2026-12-12 by script: slop-scan 0 floor and 0 hard (backdrop-blur waived inline, user asked for glass); rendered text contrast 4.5:1 or better in both themes and all panel states; no horizontal overflow at 1440, 1180 and 390px; the answer, check, confirm and undo flow; reduced motion. Not yet judged by a person on a live build.
