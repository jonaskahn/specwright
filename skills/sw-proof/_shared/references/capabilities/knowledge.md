# Knowledge capability

Builds and queries the derived knowledge graph that links groups, features, criteria,
tasks, rules, records, diagrams, Tracker keys and code paths.

## When to run

Every saved plan creation or revision runs the graph completion step. Also rebuild after other relevant content changes or when the graph is
stale. A verified no-change completion may skip a physical graph rewrite. A failed
update is reported as incomplete maintenance, not a successful refresh.

## Steps

1. Persist the requested plan and any collected assets or relationships first.
2. Evaluate drawing needs and save any justified diagram and links.
3. Refresh hashes, cards and trace data as applicable, then build or update graph
   nodes and edges with _shared/scripts/graph.py build.
4. Query the graph with _shared/scripts/graph.py map, show, neighbors, up, down, path,
   impact or context to confirm the saved plan and supported relationships are
   represented. Never invent dependencies from inference alone.

## Usage

Start with _shared/scripts/graph.py map and read the map. Pick the smallest query that
answers the question. When the first output line says stale or missing, run build
before trusting an answer; use --strict in automation. Model of nodes and edges:
_shared/references/graph-model.md. Ready-made queries: _shared/references/query-cookbook.md.

## Recaps before files

Every feature, tasks file, plan, imported source snapshot and record (decision, change request,
test case) carries a `recap` block in its front matter: a **brief** the agent writes, and counts,
names, progress and the short hash of the body, which the kit writes (never by hand). Read a
recap before a file, and open the file only to edit it or quote it:

| Need | Command |
| --- | --- |
| Where a feature stands: feature counts, each task and its status, each plan, open questions | `_shared/scripts/recap.py feature FEAT-NNN` |
| One task to build or review: its block and its plan section only | `_shared/scripts/recap.py task TASK-NNN-N` |
| A group at a glance | `_shared/scripts/recap.py group <name>` |
| One file (feature, tasks, plan, source snapshot, record) | `_shared/scripts/recap.py file <path>` |
| Files whose brief is missing or stale | `_shared/scripts/recap.py briefs` |

Add `--format json` for structured output. A recap whose `body` hash no longer matches is
rebuilt on read, so the answer is never stale. Recaps are written by `spec_hash.py --stamp`,
`review.py accept`, `chain.py confirm`, `forge.py plan|status|verify`, `batch.py settle`,
`finish.py`, and by `to_md.py` when a source is imported; `recap.py stamp --all` writes them all.
Front matter is outside every approval hash, so a recap never stales an accept.

### The brief

The brief is a complete short statement of what the document is for and what it delivers, so a
reader can decide from it alone whether to open the file. It is never text lifted from the body.

- One or two sentences, at most 240 characters, in your own words (lint L-087 refuses a copied
  sentence, a third sentence or a longer brief).
- Write it with `recap.py brief <file> --text "…"` right after you write or change the file.
  It records the body hash it was written for. When the body moves on, `finish.py` lists the
  file under `briefs_due`: rewrite the brief, or keep it with `recap.py brief <file> --confirm`
  when it still holds.
- What to say, by kind:

| Kind | The brief says |
| --- | --- |
| Feature | who it serves, what they can do once it ships, the outcome it brings |
| Tasks file | what the tasks build for the feature, by layer, and what is testable when done |
| Plan | what this plan builds, which tasks it covers, what is proven when it is done |
| Source snapshot | what the source is, who wrote it, which decisions or rules it holds |
| Record (DEC, CR, TC) | what was decided or changed and why, or what the test case proves |

A question keeps its title as its brief. The brief is shown by `recap.py feature|group|file` and
on the `INDEX.md` boards.
