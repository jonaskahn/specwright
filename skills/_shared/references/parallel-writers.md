# Parallel writers

Use this when two or more independent items (features) wait at the same station in one
scope. Every host runs the same loop, `_shared/scripts/batch.py`; a host with sub-agents
runs more items at once. Each item is checked and shown the moment it finishes. The console
(sw-view) follows the run item by item, not at the end.

## When

- Use a run for 2+ items: reserved features to specify, accepted features to write tasks for,
  submitted features to prepare for review, features whose design is to be drawn. Plans run in
  parallel too, but outside a run: each person, session or sub-agent's sw-forge claims the free
  tasks it plans and pushes the claim (`sw-forge/references/scope-gate.md`, Claims and
  take-over). For review the workers only check; accepts stay with the lead (sw-craft "Several
  features").
- Stay outside a run for one item, an amendment of published text (CR and snapshot gate) or
  an ambiguous scope. Say which, in one line.
- Workers on items that share a decision wait until the lead records it. No two workers
  invent different rules.

## How many at once

The project setting decides (`workspace.py governance set parallel`):

| `parallel` | Means |
| --- | --- |
| `auto` (default) | Fan out when this host can start sub-agents; otherwise one item at a time. Say which, in one line. |
| `on` | Fan out; a host without sub-agents stops and says so. |
| `off` | One item at a time, whatever the host can do. |

Nothing caps how many items work at once: `batch.py next` gives every item that may start.
A host without sub-agents calls `batch.py next --max 1`: the same loop, one item at a time.
`--max N` takes fewer when the host can only run N.

## The loop

1. **Prepare** what workers must not do: reserve IDs, record shared decisions, create
   skeletons (each skill says which). Then `batch.py start --round features|tasks|review|design`
   (`--items FEAT-001 ...` to name them; else the round's default for the current group). It
   refreshes the data, then takes the write-guard snapshot.
2. **Claim** with `batch.py next`. It returns the items that may start now, each with the
   files its worker may write (`allow`), and marks them `working`. An item waits until every
   run item it depends on (`depends_on`) has returned. Waves never gate a run (`chain.md`,
   Order): a freed slot is filled at once.
3. **Work.** With sub-agents, launch one worker per claimed item in a single message. Without,
   do the item yourself. A worker may report progress with `batch.py beat FEAT-NNN --note
   "..."` (its own heartbeat file only); the console shows this as unchecked.
4. **Settle each item as it returns, not at the end:** run the item's own check (the skill
   names it: hash check, task check), then `batch.py settle FEAT-NNN`, or `batch.py settle
   FEAT-NNN --failed "why"` when that check failed. Settle runs the write guard for that item
   alone (siblings may still be writing), marks it returned or failed, and rebuilds the graph
   and every data file. The console shows it at once. Then `batch.py next` again.
5. **A failed item** goes back to its own worker once (`batch.py retry FEAT-NNN`), then to the
   person; `retry --approved` only after their yes. Passing siblings are kept. A crashed worker
   or command invalidates **its target only**: that item is marked failed and its
   half-written files are reported. No sibling is undone and no other item stops.
6. **Finish** with `batch.py finish` when nothing is working. Then do the shared writes once.

## Rules

1. **One writer per file.** A worker owns its item's files only (`allow` from `next`) and its
   heartbeat. It never writes records, registry rows, RTM, graph, `.metadata/generated/`,
   status, snapshots, or a sibling's files.
2. **The lead owns shared state** and writes it once, after `finish` (and commits once with
   `checkpoint.py`, which stages only what the run wrote; a worker never does): questions
   (`record.py q new`), ID reservations, RTM columns through the trace capability, the lint
   gate, status. During the run the lead writes only what `batch.py` writes: heartbeats and
   `.metadata/generated/`, which nobody hand-writes and the guard leaves out. A shared write
   mid-run would read as a stray write of the next item returned.
3. **Brief minimal:** item ID, scope root, its `graph.py context` pack, the skill's
   references, the files it may write, the untrusted-content rule. No sibling drafts. A
   cross-item rule comes from the lead as a cited decision.
4. **Exactness by program:** citations from `cite.py stamp`, hashes from `spec_hash.py`;
   a worker never retypes either.
5. **Guard the writes** through `batch.py` (it wraps `parallel_guard.py`). The guard is
   **progress-aware**: the Dev role runs beside the BA. A progress write (a task's `Status:`,
   `Evidence:` and `Checks:` lines, the status of its plan and feature, a heartbeat, all written
   by `forge.py` or `batch.py`) is not a worker's stray write and never fails a settle. Nor is a
   Dev-owned file, which the guard leaves out: plans and session prompts
   (`work/*/FEAT-*/plans/**`, a nested CR's `plans/`), concern records (`records/concerns/`) and
   the write log. Any other change no worker owns is a stray write. It cannot be traced to one
   worker, so it fails every settle until the lead resolves it: name the file, ask the person,
   never keep or hand-edit it silently. Outside a run (another tool that fans out), use
   `parallel_guard.py snapshot` and `verify` directly; `verify --only NAME` checks one finished
   worker while others still write.
6. **Verify before trust.** A worker's "done" is not evidence. The guard, the item's check and,
   after `finish`, the lint gate are. The console shows a worker's heartbeat as "Working" and
   only a returned item as checked.
7. **Smallest capable model** for workers. Use a low-cost model for mechanical, bounded
   writes and a stronger one for cross-file reasoning. Choose from the host's available
   models; never assume a provider or hard-code a model ID. Keep independent reviewers at the
   session model unless the user selects another. Run the lint gate once at the end, not per
   item: a sibling still being written would fail it.
8. **Workers never advance a station.** The run finishes the local station; the lead then
   hands the whole batch off once by `handoff.md` (`flow: auto`: at once; `guided`: one plain
   yes covers the batch). A worker never transitions, approves or calls the next skill.

## Report

One line per item: station, condition, guard result, check result, open questions. Name
anything unverified. The lead saves questions workers proposed after `finish`, merges
duplicates, ranks the rest and asks the user at most five at once (`stop-and-ask.md`). The
others stay saved as open questions with options and a stated default, asked in the next
round.
