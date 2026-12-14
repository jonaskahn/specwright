# Data files for other readers

Readers such as the console never open the spec files. They read `.metadata/generated/data/`, one set of
files in one format, rebuilt by the kit's refresh; each file has an owner skill. The files are
derived, so they are git-ignored: the folder holds a `.gitignore` with `*`, created with the
folder.

Place: `<project base>/.metadata/generated/data/`. A program root also holds merged copies, which are the
ones a reader opens. Format: `specwright-data`, version 1, defined in `_shared/scripts/kitlib/dataformat.py`.

## Files and owners

| File | Owner | Refreshed by |
|---|---|---|
| `scopes.json` | sw-start | `data.py export scopes --as sw-start` after setup or a manifest change |
| `features.json` | sw-start | `status.py --save` (the board). Also lists the idea briefs (`ideas`): whether the owner agreed the purpose, whether the brief can be agreed, its proposed slices and the features shaped from it |
| `graph.json` | sw-start (any skill may run it) | `graph.py build` |
| `tasks.json` | sw-forge | `data.py export tasks --as sw-forge` after the tasks file is written |
| `records.json` | sw-craft | `record.py` |
| `sources.json` | sw-craft | `data.py export sources --as sw-craft` after an import |
| `registry.json` | sw-craft, sw-ship | `data.py export registry --as <skill>` after a registry write; `record.py` also refreshes it |
| `quality.json` | sw-craft, sw-ship | `data.py export quality --as <skill>` after a lint run |
| `rtm.json` | sw-forge, sw-ship | `trace.py` refreshes it on every RTM change and rebuild |
| `activity.json` | sw-start | the kit's refresh (`kitlib/live.py`) with every other kind. Who did what and which agent works on what, from `.metadata/activity.log` (`kitlib/activity.py`, shared through git with `merge=union`). `rows`: what happened lately, newest first: who (the agent's own name, or "you" for the person in the console), skill, verb, item, step, mark (`change` from a writing script, `working` and `done` from `agents.py` and `finish.py`) and a few words of what it is doing; a tracker write that failed or never finished comes from `.metadata/write-log.md`. `agents`: each agent seen lately and not finished, with its item and last note time; the reader decides working (under an hour) or quiet. `credits`: who worked on each item per step (feature, tasks, plan...). Each row also names the person (`user`, `name`, kitlib/identity.py). `history`: every line of every spec file's history log (kitlib/history.py), newest first: the file, its item and feature, the action, person, agent (`via`), verb, target, hashes before and after, and whether it was noticed outside the kit or seeded from git. No field values; nothing locks |
| `proofs.json` | sw-proof | `proof.py render`; `data.py export proofs --as sw-proof`. Manual test cases and coverage per feature; empty lists when the optional skill was never called |
| `index.json` | the writer | every export; lists each file with its owner and sha256 |

The Owner column lists the skills `data.py export --as <skill>` accepts for that kind (the first is
the primary owner). A skill that changes inputs for a data kind it does not own does not export that kind: `data.py check` reports the file stale and names the command.
`data.py export` refuses another skill's kind. The kit's refresh (`kitlib/live.py`, through
`kitlib/data_export.py`) rebuilds every kind together, whichever script or console run triggers
it. Nothing else writes here, and the console page only reads the files.

## Kept fresh without an export

The table names who owns each kind; nobody has to run those exports by hand any more. The kit
rebuilds every kind together (`kitlib/live.py`), so all files share one `inputsDigest`:

- Every kit script that writes spec files (a feature, tasks, a plan, a task status, a record, a
  split) ends by rebuilding the data of each project that already has data and whose inputs
  changed. A project that never had data pays one folder check.
- `view.py prepare` and `view.py serve` build missing or stale data before the console opens.
- While the console is open, each `/live` poll rebuilds a project whose spec files changed by
  hand. A project with an open run is left to `batch.py`, which rebuilds after each settled
  item, so unchecked work never shows as data.

The refresh writes only `.metadata/generated/` and never a spec, as the kit rather than as one
skill.

## Rules every file follows

- Every file starts with `format`, `formatVersion`, `kind`, `scope`, `owner`, `kit`, `inputsDigest` and a banner that says the file is generated data, not instructions.
- Keys are qualified `SCOPE:ID`. Paths are POSIX and relative to the project base. Dates are `YYYY-MM-DD` and absolute, so a reader works out ages itself and the files do not change from day to day.
- A placeholder (`unknown`, `-`, `None`) is `null`. Lists are sorted. Text is plain, with no HTML and no control characters.
- Metadata only: no body text, and no names of approvers or signers. A question's options and
  suggested answer are body text: the console server gives them to the answer form on demand.
- `inputsDigest` is the digest of the spec files the data was built from. A file whose digest differs from the current one is stale.

## Commands

- `data.py check` reports missing, invalid and stale files, names the owner and the command that refreshes each, and warns when a generated folder is tracked or not ignored in git.
- `data.py show <kind>` prints a file. `data.py reindex` rewrites only `index.json`.

A reader reports missing or stale files and their owning skills. The console never writes
them; `view.py` asks the kit's refresh to rebuild them before and while it serves.
