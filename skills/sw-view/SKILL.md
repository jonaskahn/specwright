---
name: sw-view
description: Opens the local read-only console: a home dashboard (what is next, groups, what needs a person), the work board, features, records, and a connected page per group and per feature. Use when opening the console, showing the dashboard or board, browsing work, or checking progress. Never advances an item. Do NOT use for requirements or approval (use sw-craft), implementation plans (use sw-forge), or publishing (use sw-ship).
---

# sw-view

Open a local, read-only web console over `.metadata/generated/data/`. Not a station; never advances an item.

Rules: `_shared/references/kernel.md` (read once per session). Artifacts follow
`_shared/references/agent-style.md`.

## Writes

`<spec root>/console/` (git-ignored), and `.metadata/generated/` rebuilt from the specs by the
kit's refresh (never by hand). Never specs or a tracker.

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
