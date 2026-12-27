# Graph model

## Nodes

Hierarchy: program, scope, group, feat, ac, task. Analysis: idea, bo, stk, risk, br, nfr, fr. Evidence: src, snapshot, q,
dec, cr, amendment (AMD), candidates (CAND). Artifacts: plan, tasks-file, feature-file, diagram, asset. External: tracker:KEY. Code: code paths named by
a plan task section's `Files:` line.

FEATURE is the BA/PO word for FEAT; there is no FEATURE node.

Feature shards carry a lifecycle projection: station, condition, available actions,
blockers, planning and publication summaries. Registry-reserved features are nodes
before feature creation. A feature's group is its folder under `work/`; a group node carries its name, goal and place in the work order.
Lifecycle DEC predecessor chains survive cache rebuilds; no station field is edited.
The graph verifies input inventory and content digest (schema version 4), including
same-size changes. A missing or stale board, or one of another schema version, cannot drive
routing: it is rebuilt. Use the
board query for structured per-feature output.

## Relations

member_of (feat to group), realizes (feat to bo, many to many), governed_by (to br, nfr, fr), sourced_from, shaped_from, source_parent (snapshot to its parent page), has_ac, has_task,
implements (task to ac, br, nfr), touches (task to code), affects (cr or dec), supersedes, illustrates (diagram),
exercises (.feature tag), derives_from (artifact to feat), supports (asset to spec item), uses_asset (spec item to
asset), published_as (feat to Tracker key), last_snapshot, mentions. A feature has no parent item in
the tracker.

## Provenance classes

- declared: a front matter field, task field, diagram spec_ids or feature tag.
- structural: an AC or task block inside its parent file.
- registry: a mapping in the ID registry.
- mentioned: an ID found in body text. Weak; never use it alone for a decision.

## Resolutions

resolved, unresolved (no definition), withdrawn (tombstone), scope-not-loaded (project not built), external (tracker or
snapshot), exists or missing (code path), no-code-root, unsafe-path.

## Files

`.metadata/` holds three kinds of file (`kitlib/paths.py` names them, except the activity log
in `kitlib/activity.py` and the material profile in `kitlib/material.py`):

| Kind | Where | Git | What |
| --- | --- | --- | --- |
| Truth | flat in `.metadata/` | tracked | `id-registry.md`, `asset-registry.md`, `rtm.md` (the trace matrix), `write-log.md`, `scan-decisions.tsv`, `provenance/`, `activity.log`, `material/` (the material profile), `READ-FIRST.md` (fixed reading order, never regenerated; `fusion` only) |
| Generated | `.metadata/generated/` | ignored | the graph, the master index, `data/`, `status.md`, lint and inventory reports |
| Run-time | `.metadata/run/` | ignored | `work/`, `history/` backups, the lifecycle lock and pending file, the publish plan |

What git ignores is listed once, in `kernel.md` (Runtime root); the spec base's own
`.gitignore` holds those lines and the checkpoint skips the same paths even when they are gone.
Nothing under `generated/` or `run/` is evidence: rebuild it, never edit it.

.metadata/generated/graph/ holds manifest.json, KNOWLEDGE-MAP.md, maps/, index.tsv (key, kind,
status, title, shard, path:line, aliases), edges-out.tsv, edges-in.tsv and shards/. A program root
has a merged copy. In `agents` the map, `maps/` and `edges-in.tsv` are left out: `graph.py map` and
`neighbors --dir in` work them out when asked.

## Master index

The same build writes these files next to the graph in .metadata/generated/, never edited by hand
(check reports an edited copy):

- INDEX.md (`fusion` only) and index.tsv: one row per artifact (key, kind, name, aliases, origin, path, status with flags, hash,
  parent, links). Flags are blocked, stale, withdrawn, superseded, index-only and untitled. Links are `rel:KEY`, and
  `~rel:KEY` for an incoming link.
- CROSSWALK.tsv: one row per legacy or external item mapping every name it has to its internal key, with
  match = matched, no-feature, no-source, ambiguous or no-register. The legacy register is
  analysis/baseline/register.tsv (legacy_id, title, group, source_ref); without one, features that have aliases
  are listed.
- ready.tsv: key, kind, status, ready, blocked_by for every live feature and task.

## Boards (INDEX.md)

In `fusion` (`audience.md`) the same build writes one `INDEX.md` into the scope root and into every folder under `inputs/`,
`analysis/`, `work/` and `records/` (each group, each feature, its `plans/` and `review/`).
Every board has the same six header lines (`# path`, `Up:`, `Holds:`, `Owner:`, `State:`,
`Next:`), then one table row per child; the columns per folder are listed in
`sw-start/references/layouts.md`, Boards. An item reserved in the registry but without a file
is listed in the folder its file will land in. A plan whose covered tasks changed is flagged
`stale`.

Each board ends with the digest of the spec it was built from. `graph.py check` reports a
missing or hand-edited board. A board is never an input: every scanner skips it
(`paths.is_view`), so the graph does not read its own output and lint does not treat it as a
record. To check a folder, read its board instead of opening the folder; if `graph.py check`
reports stale, run `graph.py build` first.

Names come from front matter (`title`, `aliases`); a reserved feature takes them from the registry Title and
Aliases columns. An empty title is flagged `untitled`, never replaced by a placeholder.
