# Publish protocol

What must hold before a write, and how a write is proven. The steps are in SKILL.md.

## Preconditions (all must hold)

- Feature front matter `status` is `accepted` or later (`in-development`, `done`): a published
  item keeps updating while it is built.
- Approval is current: a fresh accept line or sign-off for the current draft hash
  (`sha256:` short form). A plan or tasks are not a precondition.
- The publish lint report exists and shows `0 blocking error(s)`. Produce it with
  `_shared/scripts/sw_lint.py --gate publish`.
- Manifest `publish.transitions` is false. Status sync has its own opt-in, plan and confirmation
  (`references/status-sync.md`).

Any failure stops the plan. Fix it through the owning skill; never weaken a gate.

## Identity

The registry `Tracker key` is authoritative. When absent, the `feat:` label and the body marker
only name candidates. More than one candidate stops the run; so does a marker naming another
item. No candidate reads as `NEW`. An empty search right after a create is no proof: search
lags.

## The remote read

`scripts/publish.py plan` reads only the files; the tracker mirrors them
(`_shared/references/tracker.md`). Before you show the plan of an item that has a key, read the
item and compare its text and update time with what the last publish wrote (registry
`Last published draft hash`, the write log). If it changed, show the change and stop. The
person decides: change the files through a change request, or publish over the remote edit with
a new yes. Read the update time once more right before the write.

## Confirmation

The user says yes, in this session, to the exact plan just shown; you then pass its token
`PUBLISH <SCOPE>:FEAT-NNN <short-hash>`. A stored value or an earlier yes never authorizes a
write. Any later change to the draft or the plan breaks the hash.

## Execution

Every remote call is logged first as an INTENT line, then as a RESULT line, in the append-only
write log. An INTENT with no RESULT means the call may or may not have landed: look the item up
(registry key, then the marker and labels) and stop; never retry. With no way to write, stop at
the dry-run and say nothing was written. Never read a token into a report.
