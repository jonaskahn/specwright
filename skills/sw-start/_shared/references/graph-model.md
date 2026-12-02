# Graph model

## Nodes

Hierarchy: program, scope, epic, feat, ac, task. Analysis: idea, bo, stk, risk, br, nfr, fr. Evidence: src, snapshot, q,
dec, cr, amendment (AMD), candidates (CAND). Artifacts: plan, tasks-file, feature-file, diagram, asset. External: jira:KEY. Code: code paths named by
a plan task section's `Files:` line.

STORY is the BA/PO word for FEAT; there is no STORY node.

Feature shards carry a lifecycle projection: station, condition, available actions,
blockers, planning and publication summaries. Registry-reserved features are nodes
before story creation. Accepted-split DEC records declare their epic membership.
Lifecycle DEC predecessor chains survive cache rebuilds; no station field is edited.
The graph verifies input inventory and content digest (schema version 4), including
same-size changes. A missing, incompatible or stale board cannot drive routing. Use the
board query for structured per-feature output.

## Relations

member_of (feat to epic), realizes (feat or epic to bo, many to many), governed_by (to br, nfr, fr), sourced_from, shaped_from, source_parent (snapshot to its parent page), has_ac, has_task,
implements (task to ac, br, nfr), touches (task to code), affects (cr or dec), supersedes, illustrates (diagram),
exercises (.feature tag), derives_from (artifact to feat), supports (asset to spec item), uses_asset (spec item to
asset), published_as (feat to Tracker key), last_snapshot, external_parent (jira_parent), mentions.

## Provenance classes

- declared: a front matter field, task field, diagram spec_ids or feature tag.
- structural: an AC or task block inside its parent file.
- registry: a mapping in the ID registry.
- mentioned: an ID found in body text. Weak; never use it alone for a decision.

## Resolutions

resolved, unresolved (no definition), withdrawn (tombstone), scope-not-loaded (project not built), external (Jira or
snapshot), exists or missing (code path), no-code-root, unsafe-path.

## Files

`.metadata/` holds three kinds of file (`kitlib/paths.py` names every one):

| Kind | Where | Git | What |
| --- | --- | --- | --- |
| Truth | flat in `.metadata/` | tracked | `id-registry.md`, `asset-registry.md`, `write-log.md`, `scan-decisions.tsv`, `provenance/`, `READ-FIRST.md` (fixed reading order, never regenerated) |
| Generated | `.metadata/generated/` | ignored | the graph, the master index, `data/`, `rtm.md`, `status.md`, lint and inventory reports |
| Run-time | `.metadata/run/` | ignored | `work/`, `history/` backups, the lifecycle lock and pending file, the publish plan |

The spec base's own `.gitignore` lists `generated/`, `run/` and the folder views; the checkpoint
skips the same paths even when those lines are gone. Nothing under `generated/` or `run/` is
evidence: rebuild it, never edit it.

.metadata/generated/graph/ holds manifest.json, KNOWLEDGE-MAP.md, maps/, index.tsv (key, kind,
status, title, shard, path:line, aliases), edges-out.tsv, edges-in.tsv and shards/. A program root
has a merged copy.

## Master index

The same build writes these files next to the graph in .metadata/generated/, never edited by hand
(check reports an edited copy):

- INDEX.md and index.tsv: one row per artifact (key, kind, name, aliases, origin, path, status with flags, hash,
  parent, links). Flags are blocked, stale, withdrawn, superseded, index-only and untitled. Links are `rel:KEY`, and
  `~rel:KEY` for an incoming link.
- CROSSWALK.tsv: one row per legacy or external item mapping every name it has to its internal key, with
  match = matched, no-feature, no-source, ambiguous or no-register. The legacy register is
  analysis/baseline/register.tsv (legacy_id, title, group, source_ref); without one, features that have aliases
  are listed.
- ready.tsv: key, kind, status, ready, blocked_by for every live epic, feature and task.

## Folder views

The same build writes one `index.md` into each spec folder of a scope (`epics/`, `features/`,
`tasks/`, `plans/`, `records/`, `sources/`, `analysis/`, `diagrams/`, `assets/`): the folder's
owner and readers, then one row per item with ID, title, kind, status flags, ready, blocked by,
parent, short hash and file. An item reserved in the registry but without a file is listed in the
folder its file will land in. Plans are read from their front matter; a plan whose `plan_hash` no
longer matches its story is flagged `stale`.

Each view starts with the digest of the spec it was built from. `graph.py check` reports a missing
or hand-edited view. A view is never an input: every scanner skips it (`paths.is_view`), so the
graph does not read its own output and lint does not treat it as a record. To check a folder, read
its view instead of opening the folder; if `graph.py check` reports stale, run `graph.py build`
first.

Names come from front matter (`title`, `aliases`); a reserved feature takes them from the registry Title and
Aliases columns. An empty title is flagged `untitled`, never replaced by a placeholder.
