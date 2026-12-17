# Review checklist

Run before recording or promoting an approval. Evidence shapes: `approval-evidence.md`.

## Always

- [ ] The draft is the resolved feature and its scope matches the manifest.
- [ ] The lint gate (`_shared/scripts/sw_lint.py --root <project> --gate review`) shows 0 blocking
      errors and `_shared/references/dor.md` is met.
- [ ] Independent review passes (`debate.py check`), or the owner explicitly supplied a
      recorded skip reason. At `depth: light` (sign-off optional) that review is one critic.
- [ ] Every rebutted blocker or major has the reviewer's reply (`debate.py rebuttals` is
      empty), and the owner saw each finding that holds, with both sides, in the pack.
- [ ] Lenses (at most three) and personas (at most two, from the agreed brief's People) each
      had a stated reason.
- [ ] Any rewritten criterion was rehashed and the current pack shown again before acceptance.
- [ ] Each mockup, link or diagram in UI/UX Visuals matches the AC or state it is listed for;
      a mismatch returns to sw-craft.
- [ ] Advisory: note the illustration chip. A needs-illustration or check-illustration warning
      does not block approval.

## Accept (`signoff: optional`, the default)

- [ ] The user said yes in plain words to the displayed feature and hash for this exact feature, now.
- [ ] `scripts/review.py accept` wrote `ready-to-publish` (shown as accepted) and the line
      `self | accept | sha256:<12> | <date>`.

## Formal sign-off (the only path under `required`; optional under `optional`)

- [ ] The approver is in the manifest `approvers` list (account ID, role and name all match).
- [ ] The evidence URL is HTTPS and its kind is one of `comment`, `pr`, `transition`, or
      `chat` / `meeting` when the manifest `evidence.allowed_kinds` lists it (with `--session-ref`).
- [ ] The evidence hash matches the current draft hash.
- [ ] `scripts/review.py verify` exits 0, then `promote` writes the status and sign-off.

Any fail: stop and ask. Never hand-edit the status around the script; never promote or accept on
a stale hash.
