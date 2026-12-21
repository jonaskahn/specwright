# Dry-run format

`scripts/publish.py plan --level feature|task` prints the per-level dry-run: what the files
would write to the tracker. Show it to the user before any confirmation. The files are the
source of truth; the tracker mirrors them (`_shared/references/tracker.md`).

## Per-level plan

The header names the feature, the level, the tracker and its place
(`REF:FEAT-004 → publish feature to github acme/shop`), then the feature's name and aliases.
One line per item: `ID → create|update [KEY] (Type [of PARENT])`, with `labels:` and the body
hash under it, and `blocked by:` keys when the item has published dependencies. The token
`PUBLISH <SCOPE>:FEAT-NNN <hash>` binds the table, every body and the feature's draft hash, so
any edit after the yes needs a new dry-run. Names and aliases are not part of the hash. A task
level is blocked until its feature has a tracker key (`_shared/references/tracker.md`).

## Exit codes

`0` the preconditions pass and the plan is printed; `2` blocked plan or usage error.

The plan reads only the files. Drift comes from the remote read before the plan is shown
(`references/publish-protocol.md`): a changed remote item stops the write until the person
decides.
