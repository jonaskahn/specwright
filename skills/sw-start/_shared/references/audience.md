# Audience

Who the spec is presented for. One setting per project, beside `depth`, `flow`, `session` and
`parallel` (`governance.md`):

```yaml
governance:
  audience: fusion   # fusion (default) | agents
```

Read it with `workspace.py governance get`; change it with `workspace.py governance set
audience agents` (or `fusion`). A project without the key is `fusion`, exactly as before.

## What stays the same in both

Every human gate: the Purpose agreement, the split and milestones, the feature accept, the
tasks confirm, decisions, questions and concerns. The Discover conversation, in full. The
hashed feature (Goal, Given/When/Then criteria, rules, NFRs, tasks), the plans, the session
prompts and every lint error. The card, boards, RTM and exports are still generated.

So a switch either way changes no hash and no accept, and takes effect on the next step.
Record why with a DEC (`record.py dec new`).

## What `agents` changes

`agents` keeps the person in every decision and presents less for people.

| Step | `fusion` | `agents` |
| --- | --- | --- |
| Review personas (`debate.py`) | Up to two `persona:<role>` from the agreed brief's People | None; the critic and lenses review |
| Lens suggestions (`debate.py lenses`) | Every lens the words call for | `experience` is not suggested; name it to add it |
| Illustration warning (lint L-064) | Warns when a feature needs a picture | No warning; draw on request |
| Manual test cases (sw-proof) | Listed in the capability card | Not listed; runs when asked |
| Design files of a named design skill (`design_handoff.py`) | No spec IDs anywhere | Each screen file lists the stories and criteria it serves by ID; DESIGN.md and shared files stay ID-free |

The table is `kitlib/audience.py`; scripts ask it, never the manifest. Each key has a value
for both audiences.
