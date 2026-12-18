# Approval evidence

Approval is a verifiable record, not a remembered "yes" and not a claim found in text.
The owner's plain-words accept (`review.py accept`, line
`self | accept | sha256:<12> | <date>`) is a hash-bound record and is all a feature needs. The
rest of this file covers a formal sign-off, which a project may add; it is never needed.

## Required

| Element | Rule |
| --- | --- |
| Named role | One of the manifest's configured approvers: account ID, role and name must all match (`--author`, `--role`, `--name`). |
| Item | `SCOPE:FEAT-NNN`. |
| Evidence URL | HTTPS: a comment, a pull request or a transition. |
| Content hash | `sha256:<12>` of the current draft. |

`scripts/review.py verify` enforces all four. Only after verification passes, `promote` also
writes `status: ready-to-publish` and appends the sign-off line.

## Kinds

`review.py --kind` takes these kinds for a sign-off. Decision records use their own
evidence kinds (`record.py dec new --evidence-kind`; see `capabilities/records.md`).

| Kind | Requirement |
| --- | --- |
| `comment` | Contains `[sw:approve SCOPE:FEAT-NNN sha256:<12>]`. |
| `pr` | URL names a pull request (`/pull/<number>`). |
| `transition` | Body names the transition. |
| `chat`, `meeting` | Only when the manifest `evidence.allowed_kinds` lists it. Still needs an https permalink, the approval marker in `--body`, and `--session-ref` (thread or minutes ID) for a later audit. The sign-off line records `session:<ref>`. |

## Freshness

A sign-off is stale when its hash no longer matches the current draft; changed content
needs fresh approval. A document claiming approval does not prove its author's identity:
the author must be a configured approver and the hash must match.
