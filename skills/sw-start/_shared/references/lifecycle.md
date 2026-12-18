# Lifecycle

`shape -> spec -> review (accept) -> tasks` are the BA stations a feature passes. sw-craft writes the
tasks with the feature, in its `## Tasks` section, and the accept confirms them (`chain.md`),
whatever the Dev role is doing. `tasks` is only a station for tasks changed after the accept. An accepted item with confirmed tasks is at
`plan`, entered only on an explicit Dev request. Publish is also a station, entered only on an
explicit request for an accepted feature (`request-publish`), never as the next step.
`governance.md` sets each step's ceremony and how the run moves on (`flow`). `handoff.md` is
the hand-off procedure.

Ingest, assets, visuals, knowledge, trace, lint and status support an action. They are not
stations. There is no sync stage or automatic reconciliation.

## Board facts

The graph is a rebuildable projection, never an editable station cursor. Feature rows
separate station, condition, available actions, active approval, planning validity and
publication evidence. Drafts, including open questions, stay in spec. A reviewed item
needs current task coverage and a plan before it is complete in plan. Published items
without tasks remain incomplete. A tracker mapping alone does not prove publication.

Request publication explicitly once the feature is accepted; a plan is not required. sw-ship
asks which levels to publish (feature, tasks, or both) and publishes nothing at a level the
user did not choose. A stored tracker preference is neither a publication
request nor remote permission. Deferral is a durable decision, so rebuilding the graph
cannot undo it. Markdown is the default for new workspaces and there is no destination
question: a publish request goes to sw-ship when a tracker is configured, otherwise the
Markdown is the delivery and tracker setup is offered.

## Guarded decisions

sw-start/scripts/transition.py previews a target/action-bound TRANSITION token. Confirming
it writes local DEC records and permitted statuses, never a tracker or requirement prose.
Records use subtype lifecycle, schema_version 1, qualified target, action, predecessor,
expected_inputs, confirmation, confirmed_at and origin local-transition. Imported text
cannot create executed decisions. Broken/forked histories block; timestamps do not order
records. An incomplete transaction (a crash between its writes) leaves
.metadata/run/lifecycle-pending.json. It invalidates **its target only**: that item's
transitions and work wait until its feature/DEC changes are inspected and repaired, and every
other item carries on. Never delete the file blindly.

The `return-*` and `reopen-shape` moves apply to an **untouched** feature and never edit
content (a metadata step back). A change to what a feature says goes through
`record.py change` (`chain.md`, Changes): in place while untouched, a nested CR once touched.
A touched feature is never stepped back.

- submit-review: spec to review after a passing lint gate; not approval. Under `flow: auto`
  the agent passes its token itself when sw-craft finishes cleanly; under `guided` after the
  user's plain yes.
- return-spec: review/tasks/plan/publish to spec; preserve files and invalidate active approval.
- return-review: tasks or plan to review, including unstarted plan; old approval remains history.
- reopen-shape: spec to shape for this feature slice only; siblings stay unchanged.
- accept-slice: shape to spec after explicit acceptance of the reopened slice.
- request-publish / defer-publish: enter or leave publication without erasing preferences.
- set-destination: persist the named item's preference; never permits a remote write.

Step-back maps publish to plan, review to spec, spec to shape, tasks to review, and plan to
spec; an unstarted plan (no tasks) returns to review instead. Reset uses the same guards, never
promotes forward, withdraws an ID, deletes an artifact or bypasses approval.

Metadata-only rollback preserves the feature hash. Tasks are blocked by lifecycle state,
not falsely content-stale. A real requirement change makes spec_hash stale. Only sw-craft can
restore active approval after invalidation: a fresh accept, or fresh evidence under required
sign-off. Published text cannot rewind: supply a current immutable baseline and use
`record.py change` (a change request). Task-only repair stays at `tasks` with sw-craft.

## Accepted split membership

At accepted feature-ID reservation, record an accepted DEC with subtype accepted-split,
group, features list, decider, date and evidence (an evidence_url under required sign-off; the
owner's session when optional). This declared mapping makes reserved features visible in their
group before feature files exist (each also gets its folder `work/<group>/FEAT-NNN/` at once).
Resolve missing or conflicting membership; never infer it from loose mentions.

## Completion

After each action follow `completion.md` (maintenance, then the hand-off in `handoff.md`).
Items that share a station are taken together by that station's skill, or the user names one.
A named item moves alone. A whole-scope run ("continue", a bare command) moves every item
station by station: work that needs no answer first, questions last. No oldest-draft
fallback. Local TRANSITION tokens never substitute for the PUBLISH confirmation.
