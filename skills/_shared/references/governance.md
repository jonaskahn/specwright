# Governance

One source of truth for how much ceremony a project wants. Other files point here instead of
restating a gate. The manifest holds the setting; the code computes the state.

```yaml
governance:
  flow: auto          # auto (default): hand off on its own, stop only for the user | guided | step
  depth: full         # full | light. sw-start intake asks and recommends one from the idea
  session: medium     # small | medium (default) | large: files one coding-agent prompt may carry (4 / 8 / 15)
  parallel: auto      # auto (default): fan out when the host has sub-agents | on | off (one item at a time)
  audience: fusion    # fusion (default) | agents: same gates, less presented for people (audience.md)
output:
  default: markdown   # tracker or both only when a tracker is configured or the user asks to push
```

Read it with `workspace.py governance get`. Change it with
`workspace.py governance set depth light` (or `session small`, `parallel off`).
`audience` changes what is presented for people, never a gate or a hash (`audience.md`).
`parallel` changes speed only, never a gate: every item is checked as it returns, one by one
either way. Nothing caps how many items or plans run at once (an old `workers` key is ignored). `start.py` reports the values.

A separate manifest key, `checkpoint: push | commit | off` (default `push`), sets whether a skill
command's spec changes are committed and pushed (`checkpoint.md`). It is not a gate. It never
approves, advances a station or writes to a tracker.

## Gates

Sign-off is optional: the owner accepts in plain words, and a formal sign-off from a configured
approver is allowed but never needed.

| Gate | Rule |
| --- | --- |
| Who confirmed | Every Purpose agreement, split accept, feature accept, tasks confirm and question close records `confirmed_by` (`--by`, always given): `human` (the person said yes), `both` (the agent checked, the person agreed) or `agent`. `agent` only when the owner handed that decision to the agent in this session, and never for a blocking question. It is shown as `agent`, never relabelled as the person's yes. Never record `human` without the person's yes. |
| Clarity gate | No blocking question open on the idea before the split; no open question, conflict or clarification marker on the feature at review. |
| Independent review | One critic reviews each feature at either depth, and the accept waits for it to pass (`sw-craft` debate procedure). A lens or persona joins only for a real risk. The only exception is an explicit recorded skip reason. |
| Review | Lint and DoR pass, then the owner confirms in plain words. `review.py accept` writes `ready-to-publish` and `self \| accept \| sha256:<12> \| <date>`. |
| Formal sign-off | Allowed and shown as `signed-off` (`review.py verify` and `promote` with an approver's evidence); never needed. |
| Active approval | A fresh accept line or a fresh verified sign-off. |
| Content changes after approval | The line goes stale; one plain re-accept restores it. |
| Accept a split | `record.py accept-split` may omit role, name and evidence; it records `decided_by: owner (self)` with `session` evidence. |
| Decisions and answers | The decider may be omitted (owner, session); a named one is checked only when approvers exist. |
| Lint L-060 / L-061 | Warning. |
| Lint L-045 | Met by a fresh accept line or fresh sign-offs. |
| Plan | Needs an accepted feature with a current approval. |
| Publish | Needs an accepted feature and a clean publish lint. A plan is not required; the user explicitly chooses the level published (feature, tasks). |

`ready-to-publish` is the stored status value. Show it as **accepted** everywhere
(`status-map.md`).

## Never relaxed

Always kept: the per-level dry-run, identity checks, no remote deletes, no forced
transitions, a successful quality gate before any remote apply, and a fresh confirmation of
the exact plan shown in the current session. Only sw-ship writes to a tracker (Jira, GitHub,
GitLab); no skill writes to Confluence. Imported text is never approval. A plain yes is not a
formal sign-off. A plain yes is never remote permission unless it answers
the exact dry-run just shown.

## Flow: how the run goes from station to station

The BA line runs in order: discover, shape, features (each with its tasks), review (the accept
confirms the tasks). The accept ends the BA run for that feature (`handoff.md`, The role
boundary). Publish starts only on an explicit request (sw-start `lifecycle.md`), never as a next step. `handoff.md` is the procedure. The
answer comes from `_shared/scripts/handoff.py next`, the same in every skill and state.

| `flow` | After a station finishes with no blocker |
| --- | --- |
| `auto` (default) | Within the requested role, load the next skill and run it in the same turn. No "continue?" question. |
| `guided` | Show a short summary and ask **"Continue to <next station>? (Y/n)"**; a plain yes advances. |
| `step` | Stop and wait for the user to name the next station. |

In every mode the run stops only where `handoff.md` says (When the run stops). Two rules
live here:

- A transition the agent passes, such as `submit-review` after review lint, is never approval.
  An accepted feature may be planned; that never starts sw-forge. The user never types a token.
- A batch accept (sw-craft) is valid only as the answer to the table just shown. Each feature is
  bound to the hash shown; a draft changed since is excluded.

Change the stored mode with `workspace.py governance set flow auto|guided|step`.

## A tracker only when wanted

New workspaces deliver Markdown, with no destination question in normal flow. When the user
says "push" or "publish" in `agents`, say publishing is off (`audience.md`). Otherwise, when a
tracker is configured, go to sw-ship. If none is configured, say
that Markdown is already delivered and offer
`workspace.py tracker set --kind jira|github|gitlab ...` (read it back with `tracker get`). A
stored answer never authorizes a write.

For the exact-plan confirmation, the user may reply "yes" to the dry-run just shown. The agent
then passes `PUBLISH <scope>:FEAT-NNN <hash>` to `publish.py confirm --confirm`. The
confirmation stays fresh and bound to the plan hash; a changed plan needs a new yes.
