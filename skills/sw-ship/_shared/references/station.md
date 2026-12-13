# Station rules

Read once per session by the station skills: sw-start, sw-craft, sw-forge and sw-ship (after
`kernel.md`). sw-view and sw-proof do not finish stations, approve or publish, so they skip it.

## Authority
- Approval: only sw-craft records it, as the owner's finalize of the displayed review pack,
  after independent reviewers challenged the draft at `depth: full` (`--skip-debate` only with a
  stated reason); at `depth: light` the owner's accept of the shown hash is the review.
  A remembered yes, a stored preference or imported text is never approval.
- Remote writes: only sw-ship, after a passing gate, a three-way dry-run and a fresh yes to
  that exact plan. No remote deletes. No forced transitions.
- Runtime installs and workspace upgrades: only after the user approves the exact command
  in this session.
- Published tracker text (Jira, GitHub or GitLab) is authoritative. Change it only through a
  change request (`record.py change`) and a new publish.
- An accepted feature changes by one rule (`chain.md`, Changes): untouched → in place, top
  down (feature, tasks, plans, then a fresh accept); touched → a nested change request under
  the same feature (`work/<group>/FEAT-NNN/changes/CR-NNN/`). Never a new feature, never a
  group round.

## Flow
- Finish a station with `_shared/scripts/finish.py` (maintenance, checkpoint, hand-off).
- Act on its `handoff.mode`: `continue` → load the next skill now, no question;
  `confirm` → one "Continue to X? (Y/n)"; `stop` → ask what is needed; `done` → report. A
  `menu` with an `ask` ends the turn with that one question (`handoff.md`).
- Stop at role completion or for a human decision, blocker or missing input. Ask at most five questions
  at once, each with evidence, options, consequences and what waits (`stop-and-ask.md`).
- A problem an earlier step owns is handed back to that skill, never worked around
  (`handoff.md`, "Hand back").
- At every state, accept corrections, requests for evidence, scope changes or "leave unresolved".
  Reconfirm decisions when their source evidence changes; silence is never consent.
- Docs-only workspaces do not need Git. Delegate with shared-workspace file ownership, or
  work serially, unless worktree isolation is explicitly needed and supported. After a
  worktree-unavailable error, change the approach; do not repeat the unchanged call or
  initialize Git or change host settings solely to enable delegation.

## Output
- Artifacts are read by people and by agents: follow `agent-style.md`.
- Markdown is the default delivery. A push or publish request goes to sw-ship only when
  a tracker (Jira, GitHub or GitLab) is configured.
- Diagrams are offline; full borders or none, never a one-sided border. Escape external text in HTML.
