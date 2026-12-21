# Publish protocol

From accepted draft to confirmed, executed change. Every remote write binds to a fresh
confirmation of the exact plan shown.

## Preconditions (all must hold)

- Feature front matter `status` is accepted (`ready-to-publish`, `published`,
  `ready-for-dev`) or later (`in-development`, `done`): a published item keeps updating while
  it is built.
- Approval is current: a fresh accept line or sign-off for the current draft hash
  (`sha256:` short form). A plan or tasks are not a precondition.
- The publish lint report exists and shows `0 blocking error(s)`. Produce it with
  `_shared/scripts/sw_lint.py --gate publish`.
- Manifest `publish.transitions` is false. Publishing never forces transitions. Optional
  status-only sync has its own opt-in, mapped plan and confirmation (`references/status-sync.md`).

Any failure stops the plan. Fix it through the owning skill; never weaken a gate.

## Identity

The registry `Tracker key` is authoritative. When absent, the `feat:` label and the body marker
only name candidates. More than one candidate stops the run; so does a marker naming another
item. No candidate reads as `NEW`. Re-read the remote update timestamp right before an edit.

## Confirmation

The plan renders `PUBLISH <SCOPE>:FEAT-NNN <short-hash>`. The user confirms the exact plan in
this session (a plain "yes" to the dry-run just shown; the agent then passes the token). A
stored value never authorizes a write. The short hash binds the confirmed plan, so any later
change to draft or plan invalidates it. Never retry an ambiguous create: reconcile identity
and stop.

## What the plan command reads

`scripts/publish.py plan` reads the accepted draft, the registry and the manifest only. It does
not contact the tracker. The files are the source of truth; the tracker mirrors them. A remote
edit is drift, reported and never pulled back (`_shared/references/tracker.md`).

Before showing the plan of an item that already has a tracker key, read the remote item with
tracker-read and compare its text and update timestamp with what the last publish wrote
(registry `Last published draft hash`, the write log). If it changed since then, show the
change and stop. The person decides: change the files through a change request, or publish the
files over the remote edit with a new yes. Never present the printed plan as a comparison
with the remote unless that read happened.

## Execution

Every remote call is logged first as an INTENT line, then as a RESULT line, in the
append-only write log (the intent log): `tracker_apply.py apply` around each CLI call; for a
session tool, `ops` before the calls and `record --run` after them. An INTENT with no RESULT
means the call may or may not have landed. Reconcile identity against the tracker (registry key, then the body marker and
labels) and stop; never retry. The write capability runs the confirmed plan one operation at a
time and checks that each is still part of the confirmed hash. Local index rows (registry
Tracker key and State, RTM Tracker column) update only after every remote operation succeeds.
