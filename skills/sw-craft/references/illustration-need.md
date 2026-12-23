# When an illustration is needed

`kitlib/illustration.py` computes the chip from the feature text and diagram citations.
It is **needs illustration**, **no illustration**, **illustrated** or **check illustration**.
Nothing blocks submission. A skipped check differs from a considered "no illustration", which
is either a prose verdict or a recorded dismissal.

Run `scripts/illustration_check.py FEAT-NNN`. The words below are the counter's own lists, so
this note and the script cannot drift.

## Signals

Counted from the feature only. The counter never invents an actor, a state or an ID. A role
counts once, singular or with a trailing s (`customers` is `customer`). `support` is not a
role, because the verb "supports" would invent one.

Actors are the distinct roles in Goal, Business rules, and Given or When lines:

administrator, subscriber, supervisor, moderator, requester, approver, reviewer, merchant,
operator, assignee, employee, customer, shopper, auditor, analyst, cashier, manager, visitor,
seller, member, vendor, client, teller, staff, buyer, agent, guest, owner, payer, admin,
clerk, actor, user.

Branches are AC titles and business-rule lines that contain a branch word or a role, plus
each enumerated error in Edge cases (a bullet, an `IF` line, or a quoted message; a line
that says None is not an error):

unless, otherwise, except, only, else, not, or, if.

State changes are Then lines with a status in quotes or one of these verbs:

unassigned, deactivated, transferred, registered, withdrawn, suspended, cancelled, activated,
unblocked, published, completed, refunded, reversed, archived, rejected, approved, recorded,
restored, assigned, canceled, expired, deleted, removed, created, revoked, blocked, changed,
cleared, updated, unlocked, voided, issued, joined, failed, locked, opened, closed, added, left.

Hand-offs are feature IDs other than this feature, or another feature's alias, in Context and
Dependencies and relations.

Data moving between owners is a line in the behaviour sections with one of these words:

notifications, notification, payloads, receives, received, notifies, notified, payload,
receive, notify, sends, sent, send.

An item is one counted actor, branch, state change, hand-off or data line.

## Verdict

Apply in order; the first match wins. The chip that `scripts/illustration_check.py` prints
is authoritative.

1. One actor or none, and fewer than five items → **PROSE**.
2. Three or more signals, or two signals and five or more items → **DRAW**.
3. Exactly two signals, or one signal together with several actors → **UNSURE**.
4. Anything else → **PROSE**.

## Chip

| Chip | When |
| --- | --- |
| illustrated | A diagram cites this feature or its criteria, and every cited ID still exists |
| needs illustration | Verdict DRAW, no picture, and no recorded dismissal |
| no illustration | Verdict PROSE, or the author recorded a dismissal with a reason |
| check illustration | Verdict UNSURE, or a picture cites a withdrawn or missing ID |

In the `agents` audience the verdict reads ON REQUEST: no warning, and a picture only when the
person asks for one (`references/draw-on-request.md`).

A picture wins over a dismissal. A stale citation wins over a current one.

## Dismissal

Only the dismissal is stored, in front matter, which the draft hash excludes:

```yaml
illustration: none
illustration_reason: single actor, linear flow, five lines
```

Record it with `scripts/illustration_check.py FEAT-NNN --dismiss "reason"`. It writes those
two keys and leaves the body, criteria, rules and approval alone.
A reason is required. An empty reason is not a dismissal.

## Is the picture worth it

The chip counts; it cannot judge. Before drawing, finish this sentence: "After this picture the
reader knows that ...". The rest of the sentence becomes the title. No sentence, no picture:
dismiss it with that reason.

After drawing, cover the picture and read the feature. If nothing got harder to follow, the picture
repeats the text; remove it or draw the part the text does not carry.

## Existing illustration

Compare the current feature and its linked cards with the picture's visible labels, nodes,
edges, source IDs, actors, branches, quantities and boundaries.

Update the picture when any depicted fact changed, or when `scripts/check_borders.py` or
`scripts/check_offline.py` reports a finding. Leave it unchanged when only undeclared
wording, approval status or an unrelated section changed.

## Current illustration

When every depicted fact still matches and both checks pass, the chip is illustrated.
Return the existing paths, the compared source IDs and the reason the picture is current.

## Ownership

Return paths and link text. The sw-craft run writes them with `scripts/embed_diagram.py`. The
illustration check itself never edits the draft, rules, IDs or approval; a dismissal edits
front matter only. After a new or updated picture, sw-craft reruns graph and lint before
review. The embed is a body edit: the script restamps the hash. A card file, made only when
someone asks for one, is made again (`scripts/card_gen.py`). Never edit an approved feature: draw the picture and send the
embed through a change request.

## Embedding

A picture is two files and two lines.

- Files: `work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.json` (the spec; its `spec_ids` make the graph edge) and
  `work/<group>/FEAT-NNN/diagrams/FEAT-NNN.<type>.svg` (the picture, SVG by default). HTML is only a companion.
- In the feature's UI/UX, under the Visuals list: a list line with the project-relative path, and
  an image line relative to the feature file:

      - diagram — Invite to activation, AC-001-1 to AC-001-5 — work/<group>/FEAT-001/diagrams/FEAT-001.flow.svg
      ![Invite flow: member invites, system creates the account (AC-001-1 to AC-001-5)](diagrams/FEAT-001.flow.svg)

- The alt text names the criteria it shows. It serves readers who cannot see the picture.
- `scripts/illustration_check.py` prints `not embedded:` for a picture the feature does not show
  and `image not found:` for an image line with no file. Lint L-070 warns on both.
