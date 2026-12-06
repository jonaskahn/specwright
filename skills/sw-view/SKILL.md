---
name: sw-view
description: Opens the local console: a home with the decision to take first, a decisions inbox, work by group and wave across projects, features, records, a trace from group to plan with every missing link, and a page per feature, where the person can also answer questions (with the options and suggested answer sw-craft wrote), accept stories, confirm tasks, set task status and move a feature, each checked by the kit's own scripts. Use when opening the console, showing the dashboard or board, browsing work, or checking progress. The agent never advances an item through sw-view. Do NOT use for requirements or approval (use sw-craft), implementation plans (use sw-forge), or publishing (use sw-ship).
---

# sw-view

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md (the host's skill base directory). `_shared/…` is this skill's bundled copy, `<skill folder>/_shared/…`; there is no `skills/_shared/` beside the skills. Never look for these files from the project's working directory.

Open a local web console over `.metadata/generated/data/`. Not a station: the agent never
advances an item here. The person can, from the page, through the same scripts the agent uses.

Read first, once per session: `_shared/references/kernel.md` only; the agent here writes no artifact and
decides nothing (the console's scripts enforce every rule). Every other file only when a step or a table below names it.

## Writes

`<spec root>/console/` (git-ignored), and `.metadata/generated/` rebuilt from the specs by the
kit's refresh (never by hand). The agent writes no spec and no tracker through sw-view.

## What the person can do in the page

Served by `view.py serve` (not with `--read-only`), the page offers actions where an item lives:
a decision card, the feature page and the details drawer of a question, decision or task. Each runs one kit
script, the same call the agent would make, so every gate holds (`kitlib/console_act.py`):

| Item | Actions | Script |
|---|---|---|
| Idea brief | agree the purpose: the Purpose card shown, bound to the brief's hash | `discover.py agree` |
| Question | answer (with the effect on each feature), move between spec and dev, withdraw | `record.py q …` |
| Feature | accept the story, confirm tasks, mark the plan ready, open a change request (published) | `review.py accept`, `chain.py confirm`, `tasks.py --mark-ready`, `cr.py open` |
| Built feature (`done`) | request a change: an increment, a new feature that carries it (nothing else) | `record.py increment` |
| Feature | submit for review, return to spec or review, reopen or accept the slice | `transition.py` |
| Task | planned, in progress, blocked with a reason (never done: that needs the plan's checks) | `forge.py status` |
| Decision | record that a feature layer reflects it (the console lists the features that have not yet) | `chain.py apply` |

The page lists the next step first (its main button), then the other actions, then "Go back"
moves; actions that cannot run yet fold under "Not yet" with their reasons. A form suggests only
what the data holds: a question's own options and suggested answer, a feature's open questions
and waits as the reason a task is blocked.

Each action is checked first on a throwaway copy of the workspace (the dialog shows what would
change, or the script's refusal), then confirmed. It is refused while a parallel run is open, or
when the item changed since the page showed it. Writes need the page's session token and come
only from its own origin. Nothing is committed: the next `finish.py` or checkpoint does that.
The next session's `start.py --brief` (and the session hook) lists what was done in the console.

## Live

The open page updates on its own: it polls the server's `/live` every 2 s, shows each item of
an open run (a batch of features that sw-craft or sw-forge works on) as Working, Check failed or Just updated, and reloads
the data whenever it changes. Nothing to export or run again:

- `prepare` and `serve` build missing or stale data before the page opens.
- Every kit script that writes specs (a story, tasks, a plan, a task status, a record) brings
  the shown data up to date when it ends.
- Each poll rebuilds the data of a project whose spec files changed by hand (an edited story,
  a ticked task), within a poll or two. A project with an open run waits for `batch.py`, which
  refreshes after each settled item.

## Steps

0. `sh _shared/scripts/runtime.sh check`.
1. `scripts/view.py doctor --cwd <project>` (exit 1 Node missing or console damaged; 4 data stale).
2. Node missing → show `runtime.sh plan node`; install only after a yes in this session.
3. Stale or missing data needs nothing: the next step rebuilds it.
4. `scripts/view.py prepare --cwd <project>`. Local changes in console/ → ask keep or `--force`.
5. Start `view.py serve --cwd <project>` in the background; give the printed address and how to stop.

## Stop when

Node not approved; console/ has local changes; packed console fails its checksum.

## Finish

Report the address and what each screen reads. Then return to the run (`start.py` `handoff`).

## Load only when

| Need | File |
| --- | --- |
| Screens and their data | references/console.md |
| Data format and owners | _shared/references/data-format.md |
| Runtime consent | _shared/references/runtime.md |
| A step above is unclear or a script errors | references/procedure.md |
