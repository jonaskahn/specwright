# Layered writing: epics, then features, then tasks

Write one layer completely before the next, so every link has a target when it is written.
Run this order whenever the work is more than one feature.

This is the `layered` work layout. In the `compact` layout (`_shared/references/layout.md`)
there is no step 1 and steps 2 and 3 are one round: each feature's story and tasks are written
together and accepted together. `depends_on` means the same in both.

## Order

`depends_on` / `Depends on` always means **must be complete first**: story 3 that depends on
stories 1 and 2 is not planned or built until 1 and 2 are done; the same for tasks. It is never a
"related to" link. Two items that are only related get no dependency.

1. **Epics.** Create every epic first (`scripts/new_epic.py`). When one epic needs another to be
   done first, set `depends_on: [EPIC-001]` in its front matter. State the link once, on the
   dependent epic; the reverse link is generated.
2. **Features.** Reserve and write each feature under its epic. A feature that needs another
   feature's result sets `depends_on: [FEAT-001]`. Features with no link between them are
   independent: write them in parallel (`references/parallel-spec.md`). A feature with a link
   waits until its target has a story.
3. **Tasks.** Write each feature's tasks file. A task that needs another task sets
   `Depends on: TASK-001-1`. Independent features' task files are written in parallel; one
   feature's tasks are written by one writer so numbers and links stay consistent.

The first feature of a new project is Foundation, always `FEAT-000`
(`_shared/scripts/foundation.py`; it is skipped when the repository already has every piece): tooling,
lint, format, tests and the standing rules. Foundation is a hard gate, not just a convention:
`graph.py ready` blocks every feature whose `code:` is not `false` until the project's
foundation feature is done. A documentation-only feature sets `code: false` and starts at once.
Set `kind: foundation` in the foundation story's front matter; a project has one.

## Which work can run in parallel

Use graph context and declared links to order authoring: a dependent feature waits for
its source story, not for the implementation to finish. `graph.py ready --kind feat`
and `ready --all` describe execution readiness, including foundation and delivery dependencies;
they do not prevent BA specification or Dev planning of accepted work.

## After each layer

`_shared/scripts/finish.py` rebuilds the graph and reports `newly_ready`: the items whose last
blocker just finished. Start those next. Finishing an item never approves anything and never
moves work from the BA to the Dev role.

## Status

Calculated delivery status is `todo`, `in_progress` or `done`; features and epics roll it
up from their children. Dependency blocking is calculated. Stored task `Status:` instead
uses the shared task contract, including explicit `blocked` with a reason.
Read `_shared/references/task-format.md` and `_shared/references/status-map.md`.
