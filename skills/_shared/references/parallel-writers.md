# Parallel writers

Use this when two or more independent items (features) wait at the same station in one
scope. Every host runs the same loop, `_shared/scripts/batch.py`; a host with sub-agents
just runs more items at once. Each item is checked and shown the moment it finishes, so
the console (sw-view) follows the run item by item instead of at the end.

## When

- Use a run for 2+ items: reserved features to specify, accepted features to write tasks
  for, submitted features to prepare for review. Plans are never run in parallel: one plan is
  open in the whole project at a time (`sw-forge/references/scope-gate.md`). For review the workers only
  check; accepts stay with the lead (sw-craft "Several features").
- Stay outside a run for one item, an amendment of published text (CR and snapshot gate) or
  a scope that is ambiguous. Say which, in one line.
- Workers on items that share a decision wait until the lead has recorded it, so no two
  workers invent different rules.

## How many at once

The project settings decide (`workspace.py governance set parallel|workers`):

| `parallel` | Means |
| --- | --- |
| `auto` (default) | Fan out when this host can start sub-agents; otherwise one item at a time. Say which, in one line. |
| `on` | Fan out; a host without sub-agents stops and says so. |
| `off` | One item at a time, whatever the host can do. |

`workers` (1-8, default 5) caps how many items work at once. A host without sub-agents
calls `batch.py next --max 1`: the same loop, one item at a time.

## The loop

1. **Prepare** what workers must not do: reserve IDs, record shared decisions, create
   skeletons (each skill says which). Then `batch.py start --round features|tasks|review`
   (`--items FEAT-001 ...` to name them; else the round's default for the current group). It
   refreshes the data, then takes the write-guard snapshot.
2. **Claim** with `batch.py next`. It returns the items that may start now, each with the
   files its worker may write (`allow`), and marks them `working`. An item waits until every
   item of the run it depends on (`depends_on`) is settled, so there are no waves to wait for:
   a slot that frees up is filled at once.
3. **Work.** With sub-agents, launch one worker per claimed item in a single message. Without,
   do the item yourself. A worker may report progress with `batch.py beat FEAT-NNN --note
   "..."` (its own heartbeat file only); this shows in the console as unchecked.
4. **Settle each item as it returns, not at the end:** run the item's own check (the skill
   names it: hash check, task check), then `batch.py settle FEAT-NNN`, or `batch.py settle
   FEAT-NNN --failed "why"` when that check failed. Settle runs the write guard for that item
   alone (siblings may still be writing), marks it settled or failed, and rebuilds the graph
   and every data file, so the console shows it at once. Then `batch.py next` again.
5. **A failed item** goes back to its own worker once (`batch.py retry FEAT-NNN`), then to the
   person; `retry --approved` only after their yes. Passing siblings are kept. A worker or
   command that crashes invalidates **its target only**: that item is marked failed and its
   half-written files are reported; no sibling is undone and no other item stops.
6. **Finish** with `batch.py finish` when nothing is working. Then do the shared writes once.

## Rules

1. **One writer per file.** A worker owns its item's files only (`allow` from `next`) and its
   heartbeat. It never writes records, registry rows, RTM, graph, `.metadata/generated/`,
   status, snapshots, or a sibling's files.
2. **The lead owns shared state** and writes it once, after `finish` (and commits once with
   `checkpoint.py`, which stages only what the run wrote; a worker never does): questions (`record.py q new`), ID reservations,
   RTM columns through the trace capability, the lint gate, status. During the run the lead
   writes only what `batch.py` writes: heartbeats and `.metadata/generated/`, which nobody
   hand-writes and the guard leaves out. A shared write in the middle of a run would read as
   a stray write of the next item settled.
3. **Brief minimal:** item ID, scope root, its `graph.py context` pack, the skill's
   references, the files it may write, the untrusted-content rule. No sibling drafts. A
   cross-item rule comes from the lead as a cited decision.
4. **Exactness by program:** citations from `cite.py stamp`, hashes from `spec_hash.py`;
   a worker never retypes either.
5. **Guard the writes** through `batch.py` (it wraps `parallel_guard.py`). The guard is
   **progress-aware**: the Dev role runs beside the BA, so a progress write (a task's
   `Status:`, `Evidence:` and `Checks:` lines, the status of its plan and feature, a heartbeat,
   all written by `forge.py` or `batch.py`) is not a worker's stray write and never fails a
   settle. Any other change no worker owns is a stray write; it cannot be traced to one worker,
   so it fails every settle until the lead resolves it: name the file, ask the person, never
   keep or hand-edit it silently. Outside a run (another tool
   that fans out), use `parallel_guard.py snapshot` and `verify` directly; `verify --only NAME`
   checks one finished worker while others still write.
6. **Verify before trust.** A worker's "done" is not evidence: the guard, the item's check and,
   after `finish`, the lint gate are. The console shows a worker's heartbeat as "Working" and
   only a settled item as checked.
7. **Smallest capable model** for workers. Use a low-cost model for mechanical, bounded
   writes; use a stronger model when the task needs cross-file reasoning. Choose from the
   host's available models; never assume a provider or hard-code a model ID. Keep independent
   reviewers at the session model unless the user selects another. Run the lint gate once at
   the end, not per item: a sibling still being written would fail it.
8. **Workers never advance a station.** The run finishes the local station; the lead then
   hands the whole batch off once by `handoff.md` (`flow: auto`: at once; `guided`: one plain
   yes covers the batch). A worker never transitions, approves or calls the next skill.

## Report

One line per item: station, condition, guard result, check result, open questions. Name
anything unverified. Questions workers proposed are saved by the lead after `finish`. The lead
merges duplicates, ranks the rest and asks the user at most five at once (`stop-and-ask.md`);
the others stay saved as open questions with options and a stated default and are asked in
the next round.
