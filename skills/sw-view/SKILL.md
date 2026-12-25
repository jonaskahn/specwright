---
name: sw-view
description: Opens the local console: a home with the decision to take first, a decisions inbox, work by group, milestone and wave across projects, features, records, a trace from group to plan with every missing link, and a page per feature, where the person can also answer questions (with the options and suggested answer sw-craft wrote), accept features, confirm tasks, set task status and move a feature, each checked by the kit's own scripts. Use when opening the console, showing the dashboard or board, browsing work, or checking progress. The agent never advances an item through sw-view. Do NOT use for requirements or approval (use sw-craft), implementation plans (use sw-forge), or publishing (use sw-ship).
---

# sw-view

Paths: every path here is inside this skill's own folder, the one that holds this SKILL.md. `_shared/…` means `<skill folder>/_shared/…`; there is no `skills/_shared/`. Never resolve these paths from the project's working directory.

Open a local web console over `.metadata/generated/data/`. Not a station: the agent never
advances an item here. A workspace whose projects are all `agents` has no console
(`_shared/references/audience.md`). The person can, from the page, through the same scripts the agent uses.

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
| Feature | accept the feature, confirm tasks, mark the plan ready | `review.py accept`, `chain.py confirm`, `tasks.py --mark-ready` |
| Accepted or built feature | request a change: in place while no task has started, else a nested CR under the same feature | `record.py change` |
| Untouched feature | submit for review, return to spec or review, reopen or accept the slice (never a content change: that is `record.py change`) | `transition.py` |
| Task | planned, in progress, blocked with a reason (never done: that needs the plan's checks) | `forge.py status` |
| Decision | record that a feature layer reflects it (the console lists the features that have not yet) | `chain.py apply` |

Actions run scripts of other skills: sw-craft (accept a feature, agree a purpose), sw-forge (mark a
plan ready, set a task's status) and sw-start (the transitions); the shared scripts (`record.py`,
`chain.py`, `sw_lint.py`) come from any skill that ships them, and sw-craft does. An action whose
skill is not installed next to sw-view is shown disabled and names the skill to install.

Each action runs first on a throwaway copy of the workspace (the dialog shows the change or
the script's refusal), then on the person's confirm. It is refused while a parallel run is
open or when the item changed since the page showed it. Writes need the page's session token
and its own origin. Nothing is committed: the next `finish.py` or checkpoint commits. The next
`../sw-start/scripts/start.py --brief` (and the session hook) lists what was done in the console. Layout of the
actions and forms: `references/console.md`.

## Live

The open page updates itself (it polls `/live` every 2 s; `references/console.md`). Nothing
to export or rerun: `prepare` and `serve` build missing or stale data. Every kit script that
writes specs refreshes it when it ends. A poll rebuilds a project whose spec files changed by
hand (a project with an open run waits for `batch.py`).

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

Report the address and what each screen reads. Then return to the run (`../sw-start/scripts/start.py handoff`).

## Load only when

| Need | File |
| --- | --- |
| Screens and their data | references/console.md |
| Data format and owners | _shared/references/data-format.md |
| Runtime consent | _shared/references/runtime.md |
| A step above is unclear or a script errors | references/procedure.md |
